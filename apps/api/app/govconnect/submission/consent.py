"""Citizen consent validation & snapshot hashing before any external submission."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime

from app.govconnect.schemas import PreparedSubmission


class ConsentRequiredError(PermissionError):
    """Raised when an external submission is attempted without explicit citizen consent."""


def compute_payload_hash(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def grant_submission_consent(
    prepared: PreparedSubmission,
    *,
    actor_citizen_id: str,
    consent_given: bool,
) -> PreparedSubmission:
    """Record explicit citizen authorization (rejects mismatched owner)."""
    if actor_citizen_id != prepared.citizen_id:
        raise ConsentRequiredError("Only the owning citizen may authorize external submission.")
    if not consent_given:
        return prepared.model_copy(
            update={
                "consent_given": False,
                "consent_at": None,
                "submission_status": "cancelled",
            }
        )
    return prepared.model_copy(
        update={
            "consent_given": True,
            "consent_at": datetime.now(UTC),
            "submission_status": "awaiting_authorization",
        }
    )


def assert_submission_consented(prepared: PreparedSubmission, *, actor_citizen_id: str) -> None:
    if actor_citizen_id != prepared.citizen_id:
        raise ConsentRequiredError("Unauthorized: caller does not own this complaint submission.")
    if not prepared.consent_given or prepared.consent_at is None:
        raise ConsentRequiredError(
            "Explicit citizen consent is required before submitting to any external portal."
        )
