"""Audited complaint lifecycle finite-state machine with closure guards."""

from __future__ import annotations

from app.monitoring.schemas import LifecycleState

ALLOWED_TRANSITIONS: dict[LifecycleState, frozenset[LifecycleState]] = {
    "submitted": frozenset({"triaged", "assigned", "escalated", "rejected"}),
    "triaged": frozenset({"assigned", "escalated", "rejected"}),
    "assigned": frozenset({"in_progress", "awaiting_approval", "escalated", "rejected"}),
    "in_progress": frozenset({"awaiting_approval", "resolved", "escalated", "rejected"}),
    "awaiting_approval": frozenset({"in_progress", "resolved", "escalated", "rejected"}),
    "resolved": frozenset({"closed", "reopened"}),
    "closed": frozenset({"reopened"}),
    "reopened": frozenset({"assigned", "in_progress", "escalated"}),
    "escalated": frozenset(
        {"assigned", "in_progress", "awaiting_approval", "resolved", "rejected"}
    ),
    "rejected": frozenset({"reopened"}),
}


class InvalidLifecycleTransitionError(ValueError):
    """Raised when a requested complaint status transition violates lifecycle rules."""


def validate_transition(
    *,
    from_status: LifecycleState,
    to_status: LifecycleState,
    has_evidence: bool,
    officer_confirmed: bool,
) -> None:
    """Enforce allowed transitions and require confirmation/evidence before closure."""
    allowed = ALLOWED_TRANSITIONS.get(from_status, frozenset())
    if to_status not in allowed:
        raise InvalidLifecycleTransitionError(
            f"Transition '{from_status}' -> '{to_status}' is not permitted."
        )
    if to_status in ("resolved", "closed"):
        if not officer_confirmed:
            raise InvalidLifecycleTransitionError(
                f"Cannot transition to '{to_status}' without explicit officer confirmation."
            )
        if not has_evidence:
            raise InvalidLifecycleTransitionError(
                f"Cannot transition to '{to_status}' without before or after evidence."
            )
