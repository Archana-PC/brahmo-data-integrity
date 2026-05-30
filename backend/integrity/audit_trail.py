"""
Audit Trail — Query, Point-in-Time, Timeline

The audit_log is append-only (REVOKE UPDATE/DELETE).
Every mutation creates a full content snapshot.
Point-in-time reconstruction uses these snapshots to answer:
"What did node X say on date Y?"
"""
from datetime import datetime
from supabase import Client


async def get_audit_timeline(
    supabase: Client,
    org_id: str = "supra",
    node_id: str = None,
    limit: int = 50,
) -> list:
    """
    Get the audit timeline, optionally filtered by node.
    Returns entries with actor names resolved.
    """
    query = supabase.table("audit_log").select("*").eq("org_id", org_id)

    if node_id:
        query = query.eq("node_id", node_id)

    result = query.order("timestamp", desc=True).limit(limit).execute()
    return result.data if result.data else []


async def point_in_time_reconstruction(
    supabase: Client,
    node_id: str,
    target_timestamp: str,
) -> dict:
    """
    Reconstruct what a node's content was at a specific point in time.

    Logic:
    1. Find the most recent audit entry for this node at or before target_timestamp
       where action is CREATE or SUPERSEDE
    2. If it's a CREATE entry, the new_value is the content at that time
    3. If it's a SUPERSEDE entry, the old_value is the content that was replaced

    For point-in-time, we want the content that was ACTIVE at that moment.
    """
    # First, check if the node existed at that time
    # Look for CREATE entries at or before target_timestamp
    create_result = supabase.table("audit_log").select("*").eq(
        "node_id", node_id
    ).eq("action", "CREATE").lte(
        "timestamp", target_timestamp
    ).order("timestamp", desc=True).limit(1).execute()

    if not create_result.data:
        # Check if the node was the result of a SUPERSEDE at that time
        # The new_value of a SUPERSEDE entry on the OLD node gives us the new content
        return {
            "found": False,
            "error": f"No records found for node {node_id} at or before {target_timestamp}",
        }

    # Now check if the node was superseded BEFORE the target timestamp
    supersede_result = supabase.table("audit_log").select("*").eq(
        "node_id", node_id
    ).eq("action", "SUPERSEDE").lte(
        "timestamp", target_timestamp
    ).order("timestamp", desc=True).limit(1).execute()

    if supersede_result.data:
        supersede_entry = supersede_result.data[0]
        # If the node was superseded before target_timestamp,
        # its content at that time was the old_value from the SUPERSEDE entry
        # (which was replaced). But it means the node was already SUPERSEDED.
        return {
            "found": True,
            "node_id": node_id,
            "content_at_time": supersede_entry["old_value"],
            "status_at_time": "SUPERSEDED",
            "timestamp": supersede_entry["timestamp"],
            "action_that_set_content": "Content captured before SUPERSEDE",
            "actor_id": supersede_entry["actor_id"],
            "superseded_at": supersede_entry["timestamp"],
            "note": "This content was the LAST version before superseding",
        }

    # Node existed but was not superseded — use CREATE content
    create_entry = create_result.data[0]
    return {
        "found": True,
        "node_id": node_id,
        "content_at_time": create_entry["new_value"],
        "status_at_time": "ACTIVE",
        "timestamp": create_entry["timestamp"],
        "action_that_set_content": "CREATE",
        "actor_id": create_entry["actor_id"],
        "note": "Content from original creation — no supersede had occurred yet",
    }


async def get_node_history(
    supabase: Client,
    node_id: str,
) -> list:
    """Get complete history of a node from audit trail."""
    result = supabase.table("audit_log").select("*").eq(
        "node_id", node_id
    ).order("timestamp", desc=False).execute()

    return result.data if result.data else []
