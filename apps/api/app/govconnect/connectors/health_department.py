"""Authorized Public Health Department adapter (not configured; no invented endpoint)."""

from __future__ import annotations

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


class HealthDepartmentConnector(GovernmentPortalConnector):
    """Placeholder adapter for authorized public-health grievance APIs (no endpoint invented)."""

    def get_capabilities(self) -> PortalCapabilities:
        return PortalCapabilities(
            provider_code="health_department",
            provider_name="Health Department Authorized Channel",
            official_portal_url="https://meekosam.ap.gov.in/",
            supported_department_codes=[25],
            supported_categories=[
                "stagnant_water",
                "stagnant-water",
                "sanitation",
                "public_health",
                "public-health-inspection",
                "sewage",
            ],
            integration_mode="official_api",
            readiness_status="not_configured",
            submission_available=False,
            status_lookup_available=False,
            webhook_available=False,
            auth_type="official_api_pending",
            required_citizen_fields=["description", "location_address"],
            notes=(
                "Not configured. Requires an officially authorized public-health API endpoint "
                "and credentials. Not every health report is eligible for public portals."
            ),
        )

    def validate_complaint(self, package: ComplaintPackage) -> ValidationOutcome:
        has_desc = bool(
            (package.description_en or "").strip() or (package.description_te or "").strip()
        )
        return ValidationOutcome(
            valid=has_desc,
            errors=[] if has_desc else ["Complaint description is required."],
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
            provider_code="health_department",
            portal_name="Health Department Authorized Channel",
            official_url="https://meekosam.ap.gov.in/",
            integration_mode="official_api",
            submission_status="awaiting_authorization",
            idempotency_key=idempotency_key,
            citizen_id=citizen_id,
            payload={
                "internal_reference": package.reference_code,
                "categories": package.categories,
                "note": "Environmental sanitation review only — not a medical diagnosis.",
            },
        )

    async def submit_complaint(self, prepared: PreparedSubmission) -> SubmissionResult:
        return SubmissionResult(
            success=False,
            submission_status="failed",
            external_reference_id=None,
            verification_status="unverified",
            response_source="health_department_unconfigured",
            message=(
                "Health Department API is not configured. Route for human official review "
                "or use an authorized Assisted Portal channel."
            ),
            is_simulated=False,
        )

    async def get_submission_status(
        self,
        external_reference_id: str | None,
    ) -> ExternalStatusResult:
        return ExternalStatusResult(
            provider_code="health_department",
            external_reference_id=external_reference_id,
            external_status="not_configured",
            remarks="Official Health Department API status lookup is not configured.",
            verification_status="unverified",
            synced_at=datetime.now(UTC),
        )
