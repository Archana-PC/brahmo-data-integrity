"""
Legal Hold — Freeze Nodes for Medico-Legal Compliance

When a medico-legal case begins, ADMIN places a LEGAL_HOLD on affected nodes.
While under hold:
  - SUPERSEDE attempts → REJECTED + audit entry
  - CASCADE attempts → SKIPPED + CASCADE_SKIP audit entry
  - ALL READ access → logged with full content snapshot
  - Status cannot change (except release by ADMIN)

Release: ADMIN only → LEGAL_RELEASE audit entry → status returns to previous
"""
from supabase import Client


async def place_legal_hold(
    supabase: Client,
    node_ids: list,
    actor_id: str,
    reason: str,
) -> dict:
    """
    Place a LEGAL_HOLD on one or more nodes.
    Only ADMIN role can do this.
    """

    # Verify actor is ADMIN
    actor_result = supabase.table("users").select("*").eq("id", actor_id).execute()
    if not actor_result.data:
        return {"success": False, "error": f"User {actor_id} not found"}

    actor = actor_result.data[0]
    if actor["role"] != "ADMIN":
        return {
            "success": False,
            "error": f"Only ADMIN can place legal holds. User {actor_id} has role '{actor['role']}'",
        }

    results = {"held": [], "errors": [], "already_held": []}

    for node_id in node_ids:
        # Fetch the node
        node_result = supabase.table("knowledge_nodes").select("*").eq("id", node_id).execute()
        if not node_result.data:
            results["errors"].append({"node_id": node_id, "error": "Node not found"})
            continue

        node = node_result.data[0]

        # Check if already on hold
        if node["status"] == "LEGAL_HOLD":
            results["already_held"].append(node_id)
            continue

        # Cannot hold SUPERSEDED nodes (they are already final)
        if node["status"] == "SUPERSEDED":
            results["errors"].append({
                "node_id": node_id,
                "error": "Cannot place hold on SUPERSEDED node — it is already final",
            })
            continue

        previous_status = node["status"]

        # Update status to LEGAL_HOLD
        try:
            supabase.table("knowledge_nodes").update({
                "status": "LEGAL_HOLD"
            }).eq("id", node_id).execute()
        except Exception as e:
            results["errors"].append({"node_id": node_id, "error": str(e)})
            continue

        # Create LEGAL_HOLD audit entry with full content snapshot
        supabase.table("audit_log").insert({
            "node_id": node_id,
            "action": "LEGAL_HOLD",
            "old_value": node["content"],  # Full snapshot at time of hold
            "new_value": None,
            "actor_id": actor_id,
            "actor_role": "ADMIN",
            "org_id": node["org_id"],
            "reason": reason,
            "metadata": {
                "previous_status": previous_status,
                "held_at": "now",
            },
        }).execute()

        results["held"].append({
            "node_id": node_id,
            "title": node["title"],
            "previous_status": previous_status,
        })

    return {
        "success": len(results["errors"]) == 0,
        "results": results,
    }


async def release_legal_hold(
    supabase: Client,
    node_ids: list,
    actor_id: str,
    reason: str,
) -> dict:
    """
    Release a LEGAL_HOLD. ADMIN only.
    Status returns to the previous status (stored in the LEGAL_HOLD audit entry metadata).
    """

    # Verify actor is ADMIN
    actor_result = supabase.table("users").select("*").eq("id", actor_id).execute()
    if not actor_result.data:
        return {"success": False, "error": f"User {actor_id} not found"}

    actor = actor_result.data[0]
    if actor["role"] != "ADMIN":
        return {
            "success": False,
            "error": f"Only ADMIN can release legal holds. User {actor_id} has role '{actor['role']}'",
        }

    results = {"released": [], "errors": []}

    for node_id in node_ids:
        # Fetch the node
        node_result = supabase.table("knowledge_nodes").select("*").eq("id", node_id).execute()
        if not node_result.data:
            results["errors"].append({"node_id": node_id, "error": "Node not found"})
            continue

        node = node_result.data[0]

        # Must be on LEGAL_HOLD
        if node["status"] != "LEGAL_HOLD":
            results["errors"].append({
                "node_id": node_id,
                "error": f"Node is not under LEGAL_HOLD (current: {node['status']})",
            })
            continue

        # Find the previous status from the LEGAL_HOLD audit entry
        hold_entry = supabase.table("audit_log").select("metadata").eq(
            "node_id", node_id
        ).eq("action", "LEGAL_HOLD").order(
            "timestamp", desc=True
        ).limit(1).execute()

        previous_status = "ACTIVE"  # Default fallback
        if hold_entry.data and hold_entry.data[0].get("metadata", {}).get("previous_status"):
            previous_status = hold_entry.data[0]["metadata"]["previous_status"]

        # Release: update status back to previous
        try:
            supabase.table("knowledge_nodes").update({
                "status": previous_status
            }).eq("id", node_id).execute()
        except Exception as e:
            results["errors"].append({"node_id": node_id, "error": str(e)})
            continue

        # Create LEGAL_RELEASE audit entry
        supabase.table("audit_log").insert({
            "node_id": node_id,
            "action": "LEGAL_RELEASE",
            "old_value": node["content"],  # Content snapshot at release
            "new_value": None,
            "actor_id": actor_id,
            "actor_role": "ADMIN",
            "org_id": node["org_id"],
            "reason": reason,
            "metadata": {
                "released_to_status": previous_status,
                "hold_reason": "See previous LEGAL_HOLD entry",
            },
        }).execute()

        results["released"].append({
            "node_id": node_id,
            "title": node["title"],
            "restored_status": previous_status,
        })

    return {
        "success": len(results["errors"]) == 0,
        "results": results,
    }


async def log_access_to_held_node(
    supabase: Client,
    node_id: str,
    actor_id: str,
) -> None:
    """
    Log READ access to a LEGAL_HOLD node.
    Every access must be recorded with a full content snapshot.
    """
    node_result = supabase.table("knowledge_nodes").select("*").eq("id", node_id).execute()
    if not node_result.data:
        return

    node = node_result.data[0]
    if node["status"] != "LEGAL_HOLD":
        return

    # Get actor role
    actor_result = supabase.table("users").select("role").eq("id", actor_id).execute()
    actor_role = actor_result.data[0]["role"] if actor_result.data else None

    supabase.table("audit_log").insert({
        "node_id": node_id,
        "action": "ACCESS_LOGGED",
        "old_value": node["content"],  # Full content at time of access
        "new_value": None,
        "actor_id": actor_id,
        "actor_role": actor_role,
        "org_id": node["org_id"],
        "reason": "READ access to LEGAL_HOLD node — logged for compliance",
        "metadata": {"access_type": "READ"},
    }).execute()
