"""
REVOKE Manager — Database-Level Protection Verification

Attempts UPDATE/DELETE operations against the database to verify
that REVOKE is properly enforced at the PostgreSQL role level.
These tests prove the database ITSELF rejects mutations, not application code.
"""
from supabase import Client


async def run_revoke_tests(supabase: Client) -> list:
    """
    Run all 4 REVOKE verification tests.
    Each test attempts an operation that should be blocked by PostgreSQL REVOKE.

    Returns a list of test results with pass/fail status.
    """
    results = []

    # Test 1: UPDATE content should FAIL
    test1 = {
        "test_number": 1,
        "description": "UPDATE knowledge_nodes SET content = 'HACKED'",
        "expected": "ERROR: permission denied",
        "protection": "REVOKE UPDATE enforced at PostgreSQL level",
    }
    try:
        supabase.table("knowledge_nodes").update(
            {"content": "HACKED CONTENT — THIS SHOULD FAIL"}
        ).eq("id", "N-G01").execute()
        test1["result"] = "FAIL — UPDATE succeeded (REVOKE not applied!)"
        test1["passed"] = False
    except Exception as e:
        error_msg = str(e)
        if "permission denied" in error_msg.lower() or "42501" in error_msg:
            test1["result"] = f"PASS — {error_msg[:100]}"
            test1["passed"] = True
        else:
            test1["result"] = f"ERROR — Unexpected: {error_msg[:100]}"
            test1["passed"] = False
    results.append(test1)

    # Test 2: DELETE should FAIL
    test2 = {
        "test_number": 2,
        "description": "DELETE FROM knowledge_nodes WHERE id = 'N-M08'",
        "expected": "ERROR: permission denied",
        "protection": "REVOKE DELETE enforced at PostgreSQL level",
    }
    try:
        supabase.table("knowledge_nodes").delete().eq("id", "N-M08").execute()
        test2["result"] = "FAIL — DELETE succeeded (REVOKE not applied!)"
        test2["passed"] = False
    except Exception as e:
        error_msg = str(e)
        if "permission denied" in error_msg.lower() or "42501" in error_msg:
            test2["result"] = f"PASS — {error_msg[:100]}"
            test2["passed"] = True
        else:
            test2["result"] = f"ERROR — Unexpected: {error_msg[:100]}"
            test2["passed"] = False
    results.append(test2)

    # Test 3: UPDATE audit_log should FAIL
    test3 = {
        "test_number": 3,
        "description": "UPDATE audit_log SET old_value = 'TAMPERED'",
        "expected": "ERROR: permission denied",
        "protection": "Audit trail is immutable — REVOKE UPDATE/DELETE on audit_log",
    }
    try:
        supabase.table("audit_log").update(
            {"old_value": "TAMPERED VALUE — THIS SHOULD FAIL"}
        ).eq("action", "CREATE").execute()
        test3["result"] = "FAIL — Audit log UPDATE succeeded (REVOKE not applied!)"
        test3["passed"] = False
    except Exception as e:
        error_msg = str(e)
        if "permission denied" in error_msg.lower() or "42501" in error_msg:
            test3["result"] = f"PASS — {error_msg[:100]}"
            test3["passed"] = True
        else:
            test3["result"] = f"ERROR — Unexpected: {error_msg[:100]}"
            test3["passed"] = False
    results.append(test3)

    # Test 4: Column-level UPDATE on status should SUCCEED
    test4 = {
        "test_number": 4,
        "description": "UPDATE knowledge_nodes SET status = 'REVIEW_REQUIRED' (column-level GRANT)",
        "expected": "SUCCESS — column-level GRANT permits status changes",
        "protection": "Only status + superseded_by columns are writable",
    }
    try:
        # Change status to REVIEW_REQUIRED
        supabase.table("knowledge_nodes").update(
            {"status": "REVIEW_REQUIRED"}
        ).eq("id", "N-O02").execute()

        # Reset it back
        supabase.table("knowledge_nodes").update(
            {"status": "ACTIVE"}
        ).eq("id", "N-O02").execute()

        test4["result"] = "PASS — Column-level GRANT allows status update"
        test4["passed"] = True
    except Exception as e:
        error_msg = str(e)
        test4["result"] = f"FAIL — Status update rejected: {error_msg[:100]}"
        test4["passed"] = False
    results.append(test4)

    return results
