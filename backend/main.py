"""
BRAHMO Data Integrity — FastAPI Application

Append-only knowledge graph with:
- REVOKE-enforced immutability at PostgreSQL level
- SUPERSEDE pattern for "updates" (INSERT new, mark old)
- Tamper-proof audit trail with full content snapshots
- Legal hold for medico-legal compliance

CRITICAL: This application uses RAW Supabase client calls for mutations,
NOT an ORM's .save() method. ORM .save() generates full-row UPDATE which
is blocked by REVOKE. We use the Supabase client which allows us to
target specific columns for the permitted column-level updates.
"""
import os
import sys
import uuid
from datetime import datetime

# Allow running from either the root folder or backend folder
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from supabase import create_client, Client

# Load environment variables
load_dotenv()

# Initialize Supabase client
# Uses the ANON key (not service_role) so REVOKE is enforced
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

is_local_mode = not SUPABASE_URL or "your_supabase" in SUPABASE_URL or not SUPABASE_KEY or "your_supabase" in SUPABASE_KEY

app = FastAPI(
    title="BRAHMO Data Integrity",
    description="Append-only knowledge graph with database-level immutability",
    version="1.0.0",
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow any origin to make running easy
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Supabase clients
supabase: Client = None
supabase_admin: Client = None  # service_role — for admin-only operations


@app.on_event("startup")
async def startup():
    global supabase, supabase_admin
    if is_local_mode:
        from backend.sqlite_mock import init_local_db, MockSupabaseClient
        print("⚠️  SUPABASE NOT CONFIGURED OR USING PLACEHOLDERS — AUTO-SWITCHING TO LOCAL SQLite MODE")
        init_local_db()
        supabase = MockSupabaseClient()
        supabase_admin = MockSupabaseClient()
    else:
        if SUPABASE_URL and SUPABASE_KEY:
            supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        if SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY:
            supabase_admin = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)


def get_supabase() -> Client:
    global supabase
    if not supabase:
        if is_local_mode:
            from backend.sqlite_mock import init_local_db, MockSupabaseClient
            init_local_db()
            supabase = MockSupabaseClient()
            return supabase
        raise HTTPException(status_code=500, detail="Supabase not configured. Set SUPABASE_URL and SUPABASE_KEY in .env")
    return supabase


# ============================================================
# Health Check
# ============================================================

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "supabase_configured": bool(SUPABASE_URL and SUPABASE_KEY and "your_supabase" not in SUPABASE_URL),
        "local_sqlite_mode": is_local_mode,
        "service": "BRAHMO Data Integrity (FastAPI)",
    }


# ============================================================
# Users
# ============================================================

@app.get("/api/users")
async def get_users():
    db = get_supabase()
    result = db.table("users").select("*").execute()
    return result.data


# ============================================================
# Knowledge Nodes
# ============================================================

@app.get("/api/nodes")
async def get_nodes():
    db = get_supabase()
    result = db.table("knowledge_nodes").select("*").order("created_at", desc=True).execute()
    return result.data


@app.get("/api/nodes/{node_id}")
async def get_node(node_id: str, actor_id: str = None):
    db = get_supabase()
    result = db.table("knowledge_nodes").select("*").eq("id", node_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail=f"Node {node_id} not found")

    node = result.data[0]

    # If node is under LEGAL_HOLD, log access
    if node["status"] == "LEGAL_HOLD" and actor_id:
        from backend.integrity.legal_hold import log_access_to_held_node
        await log_access_to_held_node(db, node_id, actor_id)

    return node


# ============================================================
# REVOKE Verification
# ============================================================

@app.post("/api/revoke/verify")
async def verify_revoke():
    """Run all 4 REVOKE verification tests against the database."""
    db = get_supabase()
    from backend.integrity.revoke_manager import run_revoke_tests
    results = await run_revoke_tests(db)
    return {
        "tests": results,
        "all_passed": all(t["passed"] for t in results),
        "summary": "Database-level protection verified" if all(t["passed"] for t in results) else "PROTECTION GAPS DETECTED",
    }


# ============================================================
# SUPERSEDE
# ============================================================

@app.post("/api/supersede")
async def supersede_node_endpoint(request: dict):
    """
    Execute the SUPERSEDE pattern:
    INSERT new node → mark old as SUPERSEDED → audit with full snapshots
    """
    db = get_supabase()
    from backend.integrity.supersede_handler import supersede_node

    # Generate new node ID if not provided
    new_node_id = request.get("new_node_id", f"N-{uuid.uuid4().hex[:8].upper()}")

    result = await supersede_node(
        supabase=db,
        old_node_id=request["old_node_id"],
        new_node_id=new_node_id,
        new_title=request["new_title"],
        new_content=request["new_content"],
        actor_id=request["actor_id"],
        reason=request.get("reason"),
        new_type=request.get("new_type"),
        new_importance=request.get("new_importance"),
    )

    if not result["success"]:
        raise HTTPException(
            status_code=409 if result.get("legal_hold") else 400,
            detail=result["error"],
        )

    return result


# ============================================================
# Status Transitions
# ============================================================

@app.post("/api/status/change")
async def change_status(request: dict):
    """Change a node's status using the state machine."""
    db = get_supabase()
    from backend.integrity.status_machine import validate_transition

    node_id = request["node_id"]
    new_status = request["new_status"]
    actor_id = request["actor_id"]

    # Fetch current node
    node_result = db.table("knowledge_nodes").select("*").eq("id", node_id).execute()
    if not node_result.data:
        raise HTTPException(status_code=404, detail=f"Node {node_id} not found")

    node = node_result.data[0]

    # Get actor role
    actor_result = db.table("users").select("role").eq("id", actor_id).execute()
    actor_role = actor_result.data[0]["role"] if actor_result.data else None

    # Validate transition
    validation = validate_transition(node["status"], new_status, actor_role)
    if not validation["valid"]:
        raise HTTPException(status_code=400, detail=validation["reason"])

    # Execute status change via column-level grant
    db.table("knowledge_nodes").update({"status": new_status}).eq("id", node_id).execute()

    # Log audit entry
    db.table("audit_log").insert({
        "node_id": node_id,
        "action": "STATUS_CHANGE",
        "old_value": node["status"],
        "new_value": new_status,
        "actor_id": actor_id,
        "actor_role": actor_role,
        "org_id": node["org_id"],
        "reason": request.get("reason", f"Status change: {node['status']} → {new_status}"),
    }).execute()

    return {"success": True, "node_id": node_id, "old_status": node["status"], "new_status": new_status}


@app.get("/api/status/machine")
async def get_state_machine():
    """Return the state machine diagram data."""
    from backend.integrity.status_machine import get_state_machine_diagram
    return get_state_machine_diagram()


# ============================================================
# Legal Hold
# ============================================================

@app.post("/api/legal-hold/place")
async def place_hold(request: dict):
    """Place a legal hold on nodes. ADMIN only."""
    db = get_supabase()
    from backend.integrity.legal_hold import place_legal_hold

    result = await place_legal_hold(
        supabase=db,
        node_ids=request["node_ids"],
        actor_id=request["actor_id"],
        reason=request["reason"],
    )

    if not result["success"]:
        raise HTTPException(status_code=403, detail=result.get("error", "Failed to place hold"))

    return result


@app.post("/api/legal-hold/release")
async def release_hold(request: dict):
    """Release a legal hold. ADMIN only."""
    db = get_supabase()
    from backend.integrity.legal_hold import release_legal_hold

    result = await release_legal_hold(
        supabase=db,
        node_ids=request["node_ids"],
        actor_id=request["actor_id"],
        reason=request["reason"],
    )

    if not result["success"]:
        raise HTTPException(status_code=403, detail=result.get("error", "Failed to release hold"))

    return result


# ============================================================
# Audit Trail
# ============================================================

@app.get("/api/audit")
async def get_audit_trail(node_id: str = None, limit: int = 50):
    """Get audit timeline, optionally filtered by node."""
    db = get_supabase()
    from backend.integrity.audit_trail import get_audit_timeline
    entries = await get_audit_timeline(db, node_id=node_id, limit=limit)
    return entries


@app.post("/api/audit/point-in-time")
async def point_in_time(request: dict):
    """Reconstruct node content at a specific point in time."""
    db = get_supabase()
    from backend.integrity.audit_trail import point_in_time_reconstruction

    result = await point_in_time_reconstruction(
        supabase=db,
        node_id=request["node_id"],
        target_timestamp=request["target_timestamp"],
    )
    return result


@app.get("/api/audit/node/{node_id}/history")
async def node_history(node_id: str):
    """Get complete audit history for a node."""
    db = get_supabase()
    from backend.integrity.audit_trail import get_node_history
    return await get_node_history(db, node_id)


# ============================================================
# Compliance Export
# ============================================================

@app.post("/api/compliance/export")
async def compliance_export(request: dict):
    """Generate anonymized CSV export of audit trail."""
    db = get_supabase()
    from backend.integrity.compliance_export import generate_compliance_export

    csv_content = await generate_compliance_export(
        supabase=db,
        start_date=request["start_date"],
        end_date=request["end_date"],
        node_id=request.get("node_id"),
        actions=request.get("actions"),
    )

    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=brahmo_compliance_export.csv"},
    )


# ============================================================
# Edges
# ============================================================

@app.get("/api/edges")
async def get_edges():
    db = get_supabase()
    result = db.table("edges").select("*").execute()
    return result.data


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
