# BRAHMO Data Integrity Architecture

## Overview

BRAHMO's knowledge graph uses an **append-only architecture** where the application database role literally CANNOT execute UPDATE or DELETE on critical tables. This is enforced at the **PostgreSQL level**, not in application code.

## Four Layers of Protection

### Layer 1: Database-Level Revocation (Foundation)

```sql
REVOKE UPDATE, DELETE, TRUNCATE ON knowledge_nodes FROM authenticated;
REVOKE UPDATE, DELETE, TRUNCATE ON audit_log FROM authenticated;
GRANT UPDATE(status, superseded_by) ON knowledge_nodes TO authenticated;
```

**Why column-level GRANT?** We chose column-level privileges over a separate `status_transitions` table because:
- Simpler queries (no JOIN to determine current status)
- Atomic status changes (single UPDATE, not INSERT + aggregation)
- Still enforces immutability on content — only `status` and `superseded_by` can change
- Tradeoff: it IS still technically an UPDATE, but on exactly 2 non-content columns

### Layer 2: SUPERSEDE Pattern (Mechanism)

```
"Update" = INSERT new node + mark old as SUPERSEDED + audit with FULL snapshots
```

1. Fetch old node (complete content for audit snapshot)
2. Validate status transition (state machine)
3. INSERT new node with updated content + new ID
4. UPDATE old node: `SET status='SUPERSEDED', superseded_by=new_id` (column-level GRANT)
5. INSERT audit_log: action='SUPERSEDE', old_value=FULL old content, new_value=FULL new content
6. Trigger cascade invalidation on DERIVED_FROM children

**ORM Compatibility:** We use raw Supabase client calls for mutations, NOT ORM `.save()`.
ORM `.save()` generates `UPDATE table SET col1=val1, col2=val2 WHERE id=X` which is blocked
by REVOKE. The Supabase client lets us target specific columns for permitted updates.

### Layer 3: Audit Trail (Proof)

Every mutation creates an `audit_log` entry with **COMPLETE content snapshots** — not diffs.

| Action | old_value | new_value |
|--------|-----------|-----------|
| CREATE | NULL | Full content of new node |
| SUPERSEDE | Full content of OLD node | Full content of NEW node |
| STATUS_CHANGE | Previous status | New status |
| LEGAL_HOLD | Full content at time of hold | NULL |
| LEGAL_RELEASE | Full content at release | NULL |
| ACCESS_LOGGED | Full content at access time | NULL |
| CASCADE_SKIP | Full content of skipped node | NULL |

### Layer 4: Legal Hold (Compliance)

When a medico-legal case begins:
1. ADMIN places LEGAL_HOLD → status changes to 'LEGAL_HOLD'
2. SUPERSEDE attempts → REJECTED + audit entry
3. CASCADE attempts → SKIPPED + CASCADE_SKIP audit entry
4. ALL READ access → logged with full content snapshot
5. Release: ADMIN only → LEGAL_RELEASE audit entry → status returns to previous

## Cascade Invalidation

- Walks DERIVED_FROM edges from superseded node
- Marks children as REVIEW_REQUIRED
- **Bounded:** max_depth = 3 (configurable in org.config)
- **Skips:** LEGAL_HOLD nodes (logged), SUPERSEDED nodes (already final)
- Beyond depth 3: flagged for manual review

## Three-Layer Rollback Strategy

| Layer | When | How | Recovery | Data Loss |
|-------|------|-----|----------|-----------|
| **1: PR Revert** | Bad code deployed | `git revert <commit>` | Minutes | Zero |
| **2: Daily Snapshot** | Data corruption | Supabase point-in-time restore | Hours | Up to 24h |
| **3: Weekly Release** | Systemic failure | Revert to `demo-stable-YYYY-MM-DD` tag | Hours | Up to 1 week |

### DBA Access for Data Corruption

**Q: What if someone with DBA access needs to fix genuine data corruption?**

The DBA role has separate credentials, never used by the application. The DBA CAN UPDATE,
but every DBA action is logged in a separate infrastructure audit trail (e.g., CloudWatch,
not the application audit_log). This is Layer 2 — point-in-time restore from snapshot.

The separation ensures the application's immutability guarantee while allowing infrastructure recovery.

**Wrong approach:** "Give the application role UPDATE access for emergencies" — this defeats
the entire architecture.

## Innovation: Audit Log Scaling

After 2 years with 5M+ entries:
- **Partitioning:** Range partition audit_log by timestamp (monthly)
- **Indexes:** Composite index on (node_id, action, timestamp) for point-in-time queries
- **Archival:** Move old partitions to cold storage (no DELETE needed — detach partition)
- **Query optimization:** Always include timestamp range in WHERE clause
