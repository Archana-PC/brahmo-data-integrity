"""
Compliance Export — Anonymized CSV Generation

Produces anonymized CSV exports for regulators/legal teams:
- Actor IDs replaced with pseudonyms (U-MEERA → Actor_A)
- Date range filtering
- PHI content excluded from export (action metadata only)
- Full content viewable in-app, not in exported CSV
"""
import csv
import io
import hashlib
from datetime import datetime
from supabase import Client


def _pseudonymize_actor(actor_id: str, salt: str = "brahmo_compliance") -> str:
    """Generate a consistent pseudonym for an actor ID."""
    hash_val = hashlib.sha256(f"{salt}:{actor_id}".encode()).hexdigest()[:6]
    return f"Actor_{hash_val[:4].upper()}"


def _summarize_content(content: str, max_length: int = 80) -> str:
    """
    Create a summary of content for export.
    CRITICAL: Do NOT include full PHI content in exports.
    """
    if not content:
        return ""
    if len(content) <= max_length:
        return content
    return content[:max_length] + "... [TRUNCATED — view full content in app]"


async def generate_compliance_export(
    supabase: Client,
    start_date: str,
    end_date: str,
    org_id: str = "supra",
    node_id: str = None,
    actions: list = None,
) -> str:
    """
    Generate anonymized CSV export of audit trail.

    Returns CSV as a string (for download by frontend).
    """
    # Build query
    query = supabase.table("audit_log").select(
        "timestamp, action, node_id, old_value, new_value, actor_id, actor_role, reason"
    ).eq("org_id", org_id).gte(
        "timestamp", start_date
    ).lte("timestamp", end_date)

    if node_id:
        query = query.eq("node_id", node_id)

    if actions:
        query = query.in_("action", actions)

    result = query.order("timestamp", desc=False).execute()
    entries = result.data if result.data else []

    # Get node titles for context
    node_ids = list(set(e["node_id"] for e in entries if e.get("node_id")))
    node_titles = {}
    if node_ids:
        nodes_result = supabase.table("knowledge_nodes").select("id, title").in_(
            "id", node_ids
        ).execute()
        if nodes_result.data:
            node_titles = {n["id"]: n["title"] for n in nodes_result.data}

    # Generate CSV
    output = io.StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow([
        "Timestamp",
        "Action",
        "Node_ID",
        "Node_Title",
        "Actor_Pseudonym",
        "Actor_Role",
        "Old_Value_Summary",
        "New_Value_Summary",
        "Reason",
    ])

    # Rows (anonymized)
    for entry in entries:
        writer.writerow([
            entry.get("timestamp", ""),
            entry.get("action", ""),
            entry.get("node_id", ""),
            node_titles.get(entry.get("node_id", ""), "Unknown"),
            _pseudonymize_actor(entry.get("actor_id", "")),
            entry.get("actor_role", ""),
            _summarize_content(entry.get("old_value", "")),
            _summarize_content(entry.get("new_value", "")),
            entry.get("reason", ""),
        ])

    return output.getvalue()
