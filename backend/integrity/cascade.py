"""
Cascade Invalidation — Bounded DERIVED_FROM Walk

When a node is superseded, its children (connected by DERIVED_FROM edges)
should be marked REVIEW_REQUIRED since their source has changed.

Rules:
- max_depth = 3 (don't cascade beyond 3 levels)
- Skip nodes with status LEGAL_HOLD (log the skip with CASCADE_SKIP)
- Skip nodes with status SUPERSEDED (already replaced)
- Each status change creates its own audit entry
"""
from supabase import Client


async def cascade_invalidation(
    supabase: Client,
    superseded_node_id: str,
    actor_id: str,
    org_id: str,
    triggering_node_id: str,
    max_depth: int = 3,
) -> dict:
    """
    Walk DERIVED_FROM edges from the superseded node,
    marking children as REVIEW_REQUIRED up to max_depth.

    Returns summary of cascade actions taken.
    """
    results = {
        "invalidated": [],
        "skipped_legal_hold": [],
        "skipped_superseded": [],
        "depth_bounded": [],
        "total_processed": 0,
    }

    await _cascade_recursive(
        supabase=supabase,
        parent_node_id=superseded_node_id,
        actor_id=actor_id,
        org_id=org_id,
        triggering_node_id=triggering_node_id,
        current_depth=1,
        max_depth=max_depth,
        results=results,
        visited=set(),
    )

    return results


async def _cascade_recursive(
    supabase: Client,
    parent_node_id: str,
    actor_id: str,
    org_id: str,
    triggering_node_id: str,
    current_depth: int,
    max_depth: int,
    results: dict,
    visited: set,
):
    """Recursive cascade walker with depth bounding."""

    if current_depth > max_depth:
        return

    if parent_node_id in visited:
        return
    visited.add(parent_node_id)

    # Find children: nodes whose DERIVED_FROM edge points to parent_node_id
    # Edge semantics: source_id DERIVED_FROM target_id
    # So children have source_id = child, target_id = parent_node_id
    edges_result = supabase.table("edges").select("source_id").eq(
        "target_id", parent_node_id
    ).eq("edge_type", "DERIVED_FROM").execute()

    if not edges_result.data:
        return

    child_ids = [e["source_id"] for e in edges_result.data]

    for child_id in child_ids:
        if child_id in visited:
            continue

        results["total_processed"] += 1

        # Fetch child node
        child_result = supabase.table("knowledge_nodes").select("*").eq("id", child_id).execute()
        if not child_result.data:
            continue

        child_node = child_result.data[0]

        # Skip LEGAL_HOLD nodes — log the skip
        if child_node["status"] == "LEGAL_HOLD":
            results["skipped_legal_hold"].append({
                "node_id": child_id,
                "title": child_node["title"],
                "reason": "Node is under LEGAL_HOLD — cascade skipped",
            })

            # Log CASCADE_SKIP in audit trail
            supabase.table("audit_log").insert({
                "node_id": child_id,
                "action": "CASCADE_SKIP",
                "old_value": child_node["content"],
                "new_value": None,
                "actor_id": "SYSTEM",
                "actor_role": "SYSTEM",
                "org_id": org_id,
                "reason": f"Cascade from {parent_node_id} skipped — node under LEGAL_HOLD",
                "metadata": {
                    "triggering_supersede": triggering_node_id,
                    "cascade_depth": current_depth,
                    "parent_node_id": parent_node_id,
                },
            }).execute()
            continue

        # Skip already SUPERSEDED nodes
        if child_node["status"] == "SUPERSEDED":
            results["skipped_superseded"].append({
                "node_id": child_id,
                "title": child_node["title"],
            })
            continue

        # Only invalidate ACTIVE nodes
        if child_node["status"] == "ACTIVE":
            # Update status to REVIEW_REQUIRED via column-level grant
            try:
                supabase.table("knowledge_nodes").update({
                    "status": "REVIEW_REQUIRED"
                }).eq("id", child_id).execute()

                results["invalidated"].append({
                    "node_id": child_id,
                    "title": child_node["title"],
                    "depth": current_depth,
                })

                # Log STATUS_CHANGE in audit trail
                supabase.table("audit_log").insert({
                    "node_id": child_id,
                    "action": "STATUS_CHANGE",
                    "old_value": "ACTIVE",
                    "new_value": "REVIEW_REQUIRED",
                    "actor_id": "SYSTEM",
                    "actor_role": "SYSTEM",
                    "org_id": org_id,
                    "reason": f"Cascade invalidation: parent {parent_node_id} was superseded by {triggering_node_id}",
                    "metadata": {
                        "cascade_depth": current_depth,
                        "parent_node_id": parent_node_id,
                        "triggering_supersede": triggering_node_id,
                    },
                }).execute()
            except Exception as e:
                results.setdefault("errors", []).append({
                    "node_id": child_id,
                    "error": str(e),
                })

        # Recurse into children (bounded by max_depth)
        if current_depth < max_depth:
            await _cascade_recursive(
                supabase=supabase,
                parent_node_id=child_id,
                actor_id=actor_id,
                org_id=org_id,
                triggering_node_id=triggering_node_id,
                current_depth=current_depth + 1,
                max_depth=max_depth,
                results=results,
                visited=visited,
            )
        else:
            results["depth_bounded"].append({
                "node_id": child_id,
                "title": child_node["title"],
                "bounded_at_depth": current_depth,
                "note": "Further cascade stopped — max_depth reached. Flag for manual review.",
            })
