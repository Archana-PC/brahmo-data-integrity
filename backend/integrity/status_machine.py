"""
Status Transition State Machine

Enforces valid status transitions for knowledge nodes.
SUPERSEDED is FINAL — nothing can transition out of it.
LEGAL_HOLD freezes nodes — only ADMIN can place/release.
"""

# Valid transitions: { from_status: [allowed_to_statuses] }
VALID_TRANSITIONS = {
    "ACTIVE": ["SUPERSEDED", "REVIEW_REQUIRED", "EXPIRED", "LEGAL_HOLD"],
    "REVIEW_REQUIRED": ["ACTIVE"],  # After review confirmed
    "LEGAL_HOLD": ["ACTIVE", "REVIEW_REQUIRED"],  # ADMIN release only → returns to previous
    "SUPERSEDED": [],  # FINAL — no transitions allowed
    "EXPIRED": ["ACTIVE"],  # Re-activation after review
}

# Roles that can trigger specific transitions
TRANSITION_PERMISSIONS = {
    ("ACTIVE", "LEGAL_HOLD"): ["ADMIN"],
    ("LEGAL_HOLD", "ACTIVE"): ["ADMIN"],
    ("LEGAL_HOLD", "REVIEW_REQUIRED"): ["ADMIN"],
    ("ACTIVE", "SUPERSEDED"): ["ADMIN", "HOD", "EDITOR"],
    ("ACTIVE", "REVIEW_REQUIRED"): ["ADMIN", "HOD", "EDITOR"],  # Usually system/cascade
    ("ACTIVE", "EXPIRED"): ["ADMIN", "HOD"],
    ("REVIEW_REQUIRED", "ACTIVE"): ["ADMIN", "HOD", "EDITOR"],
    ("EXPIRED", "ACTIVE"): ["ADMIN", "HOD"],
}


def validate_transition(current_status: str, new_status: str, actor_role: str = None) -> dict:
    """
    Validate whether a status transition is allowed.

    Returns:
        dict with 'valid' (bool), 'reason' (str), and 'requires_admin' (bool)
    """
    # Check if current status exists
    if current_status not in VALID_TRANSITIONS:
        return {
            "valid": False,
            "reason": f"Unknown current status: {current_status}",
            "requires_admin": False,
        }

    # SUPERSEDED is FINAL
    if current_status == "SUPERSEDED":
        return {
            "valid": False,
            "reason": "SUPERSEDED is FINAL — no transitions allowed. "
                       "A superseded node cannot be reactivated or modified.",
            "requires_admin": False,
        }

    # Check if transition is in the allowed list
    allowed = VALID_TRANSITIONS.get(current_status, [])
    if new_status not in allowed:
        return {
            "valid": False,
            "reason": f"Transition {current_status} → {new_status} is not permitted. "
                       f"Allowed transitions from {current_status}: {allowed}",
            "requires_admin": False,
        }

    # Check role permissions
    transition_key = (current_status, new_status)
    allowed_roles = TRANSITION_PERMISSIONS.get(transition_key, [])

    if actor_role and allowed_roles and actor_role not in allowed_roles:
        requires_admin = "ADMIN" in allowed_roles
        return {
            "valid": False,
            "reason": f"Role '{actor_role}' cannot perform {current_status} → {new_status}. "
                       f"Required roles: {allowed_roles}",
            "requires_admin": requires_admin,
        }

    return {
        "valid": True,
        "reason": f"Transition {current_status} → {new_status} is permitted.",
        "requires_admin": "ADMIN" in allowed_roles and len(allowed_roles) == 1,
    }


def get_state_machine_diagram() -> dict:
    """Return the full state machine for frontend visualization."""
    return {
        "states": list(VALID_TRANSITIONS.keys()),
        "transitions": [
            {
                "from": from_status,
                "to": to_status,
                "requires_admin": "ADMIN" in TRANSITION_PERMISSIONS.get(
                    (from_status, to_status), []
                ) and len(TRANSITION_PERMISSIONS.get((from_status, to_status), [])) == 1,
            }
            for from_status, to_statuses in VALID_TRANSITIONS.items()
            for to_status in to_statuses
        ],
        "final_states": ["SUPERSEDED"],
        "frozen_states": ["LEGAL_HOLD"],
    }
