"""Base class for realistic, strictly labeled local mock government connectors."""

from __future__ import annotations

import itertools
from datetime import UTC, datetime

from app.govconnect.connectors.base import GovernmentPortalConnector
from app.govconnect.schemas import (
    ComplaintPackage,
    ExternalStatusResult,
    PortalCapabilities,
    PreparedSubmission,
    SubmissionResult,
    ValidationOutcome,
)
from app.govconnect.tracking.mock_status_engine import (
    DEMO_RESPONSE_DISCLAIMER,
    MOCK_STATUS_PIPELINE,
)


class MockGovernmentPortalConnector(GovernmentPortalConnector):
    """Local simulator — NEVER makes outbound HTTP calls to real government portals."""

    provider_code: str
    provider_name: str
    reference_prefix: str
    official_portal_url: str
    supported_department_codes: list[int]
    supported_categories: list[str]
    acknowledgement_template: str

    def __init__(self) -> None:
        self._counter = itertools.count(1)
        self._records: dict[str, dict] = {}

    def _generate_demo_ref(self) -> str:
        year = datetime.now(UTC).year
        seq = next(self._counter)
        return f"DEMO-{self.reference_prefix}-{year}-{seq:06d}"

    def reset_state(self) -> None:
        self._counter = itertools.count(1)
        self._records.clear()

    def get_capabilities(self) -> PortalCapabilities:
        return PortalCapabilities(
            provider_code=self.provider_code,
            provider_name=self.provider_name,
            official_portal_url=self.official_portal_url,
            supported_department_codes=self.supported_department_codes,
            supported_categories=self.supported_categories,
            integration_mode="sandbox",
            readiness_status="sandbox_only",
            submission_available=True,
            status_lookup_available=True,
            webhook_available=False,
            auth_type="none",
            required_citizen_fields=["description", "categories"],
            notes=(
                f"{DEMO_RESPONSE_DISCLAIMER} Informational reference: {self.official_portal_url}."
            ),
        )

    def validate_complaint(self, package: ComplaintPackage) -> ValidationOutcome:
        errors: list[str] = []
        missing: list[str] = []
        if not ((package.description_en or "").strip() or (package.description_te or "").strip()):
            missing.append("description")
            errors.append("Complaint description is required.")
        allowed = set(self.supported_categories)
        if not any(cat in allowed for cat in package.categories):
            errors.append(
                f"None of categories {package.categories} are supported by {self.provider_name}."
            )
        return ValidationOutcome(valid=len(errors) == 0, errors=errors, missing_fields=missing)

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
            provider_code=self.provider_code,
            portal_name=self.provider_name,
            official_url=self.official_portal_url,
            integration_mode="sandbox",
            submission_status="awaiting_authorization",
            idempotency_key=idempotency_key,
            citizen_id=citizen_id,
            is_simulated=True,
            label=DEMO_RESPONSE_DISCLAIMER,
            verification_status="simulated_demo",
            payload={
                "internal_reference": package.reference_code,
                "provider": self.provider_code,
                "categories": package.categories,
                "department_code": package.department_code,
                "description_en": package.description_en,
                "description_te": package.description_te,
                "location_address": package.location_address,
                "coordinates": (
                    {"lat": package.latitude, "lng": package.longitude}
                    if package.latitude is not None and package.longitude is not None
                    else None
                ),
                "disclaimer": DEMO_RESPONSE_DISCLAIMER,
            },
        )

    async def submit_complaint(self, prepared: PreparedSubmission) -> SubmissionResult:
        now = datetime.now(UTC)
        ref = self._generate_demo_ref()
        initial_step = MOCK_STATUS_PIPELINE[0]
        msg = f"{self.acknowledgement_template} [{DEMO_RESPONSE_DISCLAIMER}]"
        self._records[ref] = {
            "status": initial_step.status,
            "remarks": msg,
            "updated_at": now,
        }
        return SubmissionResult(
            success=True,
            submission_status="submitted",
            external_reference_id=ref,
            verification_status="simulated_demo",
            response_source=f"mock_{self.provider_code}",
            message=msg,
            is_simulated=True,
            label=DEMO_RESPONSE_DISCLAIMER,
            official_tracking_url=self.official_portal_url,
            submitted_at=now,
            raw_summary={
                "is_simulated": True,
                "provider_reference_id": ref,
                "status": initial_step.status,
                "disclaimer": DEMO_RESPONSE_DISCLAIMER,
            },
        )

    def apply_simulated_status(self, external_reference_id: str, status: str, remarks: str) -> None:
        self._records[external_reference_id] = {
            "status": status,
            "remarks": remarks,
            "updated_at": datetime.now(UTC),
        }

    async def get_submission_status(
        self,
        external_reference_id: str | None,
    ) -> ExternalStatusResult:
        now = datetime.now(UTC)
        record = self._records.get(external_reference_id or "")
        return ExternalStatusResult(
            provider_code=self.provider_code,
            external_reference_id=external_reference_id,
            external_status=record["status"] if record else "NOT_FOUND — DEMO",
            remarks=(
                record["remarks"]
                if record
                else f"No simulated record found for reference. [{DEMO_RESPONSE_DISCLAIMER}]"
            ),
            verification_status="simulated_demo",
            is_simulated=True,
            label=DEMO_RESPONSE_DISCLAIMER,
            tracking_url=self.official_portal_url,
            synced_at=now,
        )
