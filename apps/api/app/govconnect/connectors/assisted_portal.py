"""Reusable Assisted Portal helper (citizen completes OTP/CAPTCHA/login directly)."""

from __future__ import annotations

from app.govconnect.schemas import PreparedSubmission


def record_citizen_official_reference(
    prepared: PreparedSubmission,
    *,
    external_reference_id: str,
) -> PreparedSubmission:
    """Record a citizen-entered official registration number honestly as `citizen_provided`."""
    cleaned = external_reference_id.strip()
    if not cleaned:
        raise ValueError("Official registration reference ID cannot be empty.")
    return prepared.model_copy(
        update={
            "external_reference_id": cleaned,
            "submission_status": "manual_verification_required",
            "verification_status": "citizen_provided",
            "external_status": "CITIZEN_SUBMITTED_UNVERIFIED",
            "external_remarks": (
                "Reference ID provided by citizen after self-submission on the official portal. "
                "Pending manual/official verification."
            ),
        }
    )
