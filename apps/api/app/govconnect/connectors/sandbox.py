"""GOVCONNECT 360 Sandbox Connector — clearly labeled simulator for hackathon demos."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from app.govconnect.config import SANDBOX_LABEL
from app.govconnect.connectors.base import GovernmentPortalConnector
from app.govconnect.schemas import (
    ComplaintPackage,
    ExternalStatusResult,
    NormalizedStatusEvent,
    PortalCapabilities,
    PreparedSubmission,
    SubmissionResult,
    ValidationOutcome,
)


class SandboxConnector(GovernmentPortalConnector):
    """Fully working simulator returning explicitly labeled DEMO responses."""

    def __init__(self) -> None:
        self._records: dict[str, dict] = {}

    def get_capabilities(self) -> PortalCapabilities:
        return PortalCapabilities(
            provider_code="sandbox",
            provider_name="GOVCONNECT Sandbox Simulator",
            official_portal_url="https://sandbox.invalid/govconnect",
            supported_department_codes=[10, 12, 25],
            supported_categories=[
                "garbage",
                "drainage",
                "sewage",
                "road_damage",
                "streetlight",
                "drinking_water",
                "stagnant_water",
                "sanitation",
                "public_health",
            ],
            integration_mode="sandbox",
            readiness_status="sandbox_only",
            submission_available=True,
            status_lookup_available=True,
            webhook_available=True,
            auth_type="none",
            notes=SANDBOX_LABEL,
        )

    def validate_complaint(self, package: ComplaintPackage) -> ValidationOutcome:
        has_desc = bool(
            (package.description_en or "").strip() or (package.description_te or "").strip()
        )
        return ValidationOutcome(
            valid=has_desc and bool(package.categories),
            errors=[] if has_desc else ["Description required."],
            missing_fields=[] if has_desc else ["description"],
        )

    def prepare_submission(
        self,
        package: ComplaintPackage,
        *,
        submission_id: str,
        idempotency_key: str,
        citizen_id: str,
    ) -> PreparedSubmission:
        return PreparedSubmission(
            submission_id=submission_id,
            complaint_id=package.complaint_id,
            provider_code="sandbox",
            portal_name="GOVCONNECT Sandbox Simulator",
            official_url="https://sandbox.invalid/govconnect",
            integration_mode="sandbox",
            submission_status="awaiting_authorization",
            idempotency_key=idempotency_key,
            citizen_id=citizen_id,
            is_simulated=True,
            label=SANDBOX_LABEL,
            verification_status="simulated_demo",
            payload={
                "internal_reference": package.reference_code,
                "categories": package.categories,
                "description_en": package.description_en,
                "description_te": package.description_te,
                "location_address": package.location_address,
                "simulated_notice": SANDBOX_LABEL,
            },
        )

    async def submit_complaint(self, prepared: PreparedSubmission) -> SubmissionResult:
        now = datetime.now(UTC)
        sim_ref = f"SIM-PV-{uuid.uuid4().hex[:8].upper()}"
        self._records[sim_ref] = {
            "status": "RECEIVED_SIMULATED",
            "remarks": f"{SANDBOX_LABEL} — Simulated acknowledgment generated.",
            "updated_at": now,
        }
        return SubmissionResult(
            success=True,
            submission_status="submitted",
            external_reference_id=sim_ref,
            verification_status="simulated_demo",
            response_source="govconnect_sandbox",
            message=f"{SANDBOX_LABEL}. Simulated reference: {sim_ref}",
            is_simulated=True,
            label=SANDBOX_LABEL,
            submitted_at=now,
            raw_summary={"mode": "sandbox", "simulated": True, "reference": sim_ref},
        )

    async def get_submission_status(
        self,
        external_reference_id: str | None,
    ) -> ExternalStatusResult:
        now = datetime.now(UTC)
        record = self._records.get(external_reference_id or "")
        return ExternalStatusResult(
            provider_code="sandbox",
            external_reference_id=external_reference_id,
            external_status=record["status"] if record else "NOT_FOUND_SIMULATED",
            remarks=record["remarks"] if record else f"{SANDBOX_LABEL} — No matching sandbox ID.",
            verification_status="simulated_demo",
            is_simulated=True,
            label=SANDBOX_LABEL,
            synced_at=now,
        )

    def receive_status_event(
        self,
        payload: dict,
        *,
        signature_verified: bool,
    ) -> NormalizedStatusEvent | None:
        ref = str(payload.get("external_reference_id") or "").strip()
        status = str(payload.get("status") or "").strip()
        if not ref or not status:
            return None
        now = datetime.now(UTC)
        self._records[ref] = {
            "status": status,
            "remarks": str(payload.get("remarks") or SANDBOX_LABEL),
            "updated_at": now,
        }
        return NormalizedStatusEvent(
            provider_code="sandbox",
            external_reference_id=ref,
            external_status=status,
            remarks=f"{SANDBOX_LABEL} — {payload.get('remarks', '')}".strip(" —"),
            event_source="sandbox_event",
            signature_verified=signature_verified,
            is_simulated=True,
            event_timestamp=now,
        )
