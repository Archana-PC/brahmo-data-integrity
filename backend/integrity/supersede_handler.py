"""
SUPERSEDE Handler — The Core Mutation Pattern

When content needs to change, we NEVER UPDATE the existing row.
Instead:
  1. INSERT a new node with the updated content
  2. UPDATE old node's status → 'SUPERSEDED' and superseded_by → new_node_id
     (only works because of column-level GRANT on status, superseded_by)
  3. INSERT audit_log entry with FULL old_value and new_value snapshots
  4. Trigger cascade invalidation on DERIVED_FROM children

This is the ONLY way to "edit" in an append-only architecture.
"""
import uuid
from datetime import datetime, timezone
from supabase import Client
from backend.integrity.status_machine import validate_transition
from backend.integrity.cascade import cascade_invalidation


async def supersede_node(
    supabase: Client,
    old_node_id: str,
    new_node_id: str,
    new_title: str,
    new_content: str,
    actor_id: str,
    reason: str = None,
    new_type: str = None,
    new_importance: float = None,
) -> dict:
    """
    Execute the SUPERSEDE pattern:
    1. Fetch the old node (full content for audit snapshot)
    2. Validate transition (check status machine)
    3. INSERT new node with updated content
    4. UPDATE old node: status='SUPERSEDED', superseded_by=new_node_id
    5. INSERT audit_log with FULL content snapshots (not diffs!)
    6. Trigger cascade invalidation on derived children
    """

    # Step 1: Fetch the old node — complete snapshot for audit
    old_result = supabase.table("knowledge_nodes").select("*").eq("id", old_node_id).execute()
    if not old_result.data:
        return {"success": False, "error": f"Node {old_node_id} not found"}

    old_node = old_result.data[0]

    # Step 2: Check if node is under LEGAL_HOLD
    if old_node["status"] == "LEGAL_HOLD":
        # Log the rejected attempt
        supabase.table("audit_log").insert({
            "node_id": old_node_id,
            "action": "ACCESS_LOGGED",
            "old_value": old_node["content"],
            "new_value": None,
            "actor_id": actor_id,
            "actor_role": None,
            "org_id": old_node["org_id"],
            "reason": f"SUPERSEDE REJECTED — Node is under LEGAL_HOLD. Reason: {reason}",
            "metadata": {"attempted_action": "SUPERSEDE", "rejected": True},
        }).execute()

        return {
            "success": False,
            "error": f"Node {old_node_id} is under LEGAL_HOLD. Cannot supersede. "
                     f"Contact ADMIN to release the hold first.",
            "legal_hold": True,
        }

    # Step 3: Validate status transition
    # Get actor's role
    actor_result = supabase.table("users").select("role").eq("id", actor_id).execute()
    actor_role = actor_result.data[0]["role"] if actor_result.data else None

    validation = validate_transition(old_node["status"], "SUPERSEDED", actor_role)
    if not validation["valid"]:
        return {"success": False, "error": validation["reason"]}

    # Step 4: INSERT new node
    new_node_data = {
        "id": new_node_id,
        "org_id": old_node["org_id"],
        "type": new_type or old_node["type"],
        "title": new_title,
        "content": new_content,
        "importance": new_importance or old_node["importance"],
        "status": "ACTIVE",
        "department": old_node["department"],
        "compliance_tags": old_node.get("compliance_tags", []),
        "created_by": actor_id,
    }

    try:
        supabase.table("knowledge_nodes").insert(new_node_data).execute()
    except Exception as e:
        return {"success": False, "error": f"Failed to insert new node: {str(e)}"}

    # Step 5: UPDATE old node — ONLY status and superseded_by (column-level GRANT)
    try:
        supabase.table("knowledge_nodes").update({
            "status": "SUPERSEDED",
            "superseded_by": new_node_id,
        }).eq("id", old_node_id).execute()
    except Exception as e:
        return {"success": False, "error": f"Failed to update old node status: {str(e)}"}

    # Step 6: INSERT audit_log with FULL content snapshots
    audit_entry = {
        "node_id": old_node_id,
        "action": "SUPERSEDE",
        "old_value": old_node["content"],  # FULL snapshot — not a diff!
        "new_value": new_content,           # FULL snapshot of new content
        "actor_id": actor_id,
        "actor_role": actor_role,
        "org_id": old_node["org_id"],
        "reason": reason or f"Superseded by {new_node_id}",
        "metadata": {
            "old_node_id": old_node_id,
            "new_node_id": new_node_id,
            "old_title": old_node["title"],
            "new_title": new_title,
        },
    }

    try:
        supabase.table("audit_log").insert(audit_entry).execute()
    except Exception as e:
        return {"success": False, "error": f"Failed to create audit entry: {str(e)}"}

    # Also log the CREATE for the new node
    create_entry = {
        "node_id": new_node_id,
        "action": "CREATE",
        "old_value": None,
        "new_value": new_content,
        "actor_id": actor_id,
        "actor_role": actor_role,
        "org_id": old_node["org_id"],
        "reason": f"Created as superseding replacement for {old_node_id}",
        "metadata": {"supersedes": old_node_id},
    }
    supabase.table("audit_log").insert(create_entry).execute()

    # Step 7: Create SUPERSEDES edge
    try:
        supabase.table("edges").insert({
            "source_id": new_node_id,
            "target_id": old_node_id,
            "edge_type": "SUPERSEDES",
        }).execute()
    except Exception:
        pass  # Non-critical

    # Step 8: Cascade invalidation on derived children
    cascade_results = await cascade_invalidation(
        supabase=supabase,
        superseded_node_id=old_node_id,
        actor_id=actor_id,
        org_id=old_node["org_id"],
        triggering_node_id=new_node_id,
    )

    return {
        "success": True,
        "old_node": {
            "id": old_node_id,
            "title": old_node["title"],
            "status": "SUPERSEDED",
            "content_preserved": True,
        },
        "new_node": {
            "id": new_node_id,
            "title": new_title,
            "status": "ACTIVE",
        },
        "audit_entry_created": True,
        "full_snapshot_in_audit": True,
        "cascade_results": cascade_results,
    }
