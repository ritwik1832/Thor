"""CPGRAMS (Centralized Public Grievance Redress & Monitoring System) connector."""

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


class CpgramsConnector(GovernmentPortalConnector):
    """Official URL: https://pgportal.gov.in/ (Assisted Portal Mode)."""

    OFFICIAL_URL = "https://pgportal.gov.in/"

    def get_capabilities(self) -> PortalCapabilities:
        return PortalCapabilities(
            provider_code="cpgrams",
            provider_name="CPGRAMS (pgportal.gov.in)",
            official_portal_url=self.OFFICIAL_URL,
            supported_department_codes=[10, 12, 25],
            supported_categories=["public_health", "sanitation", "drinking_water", "road_damage"],
            integration_mode="assisted_portal",
            readiness_status="assisted_only",
            submission_available=False,
            status_lookup_available=False,
            webhook_available=False,
            auth_type="citizen_portal_login",
            required_citizen_fields=["description"],
            notes="Eligible Central Government & public-authority grievances. Assisted mode only.",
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
            provider_code="cpgrams",
            portal_name="CPGRAMS (pgportal.gov.in)",
            official_url=self.OFFICIAL_URL,
            integration_mode="assisted_portal",
            submission_status="awaiting_authorization",
            idempotency_key=idempotency_key,
            citizen_id=citizen_id,
            payload={
                "internal_reference": package.reference_code,
                "categories": package.categories,
                "description_en": package.description_en,
            },
            assisted_instructions=[
                f"1. Open official CPGRAMS portal: {self.OFFICIAL_URL}",
                "2. Log in with your own account and complete verification.",
                "3. Submit eligible public-authority grievances and save your registration ID.",
            ],
        )

    async def submit_complaint(self, prepared: PreparedSubmission) -> SubmissionResult:
        return SubmissionResult(
            success=False,
            submission_status="awaiting_citizen_action",
            external_reference_id=None,
            verification_status="unverified",
            response_source="assisted_portal_handoff",
            message="CPGRAMS requires direct citizen submission on pgportal.gov.in.",
            is_simulated=False,
            official_tracking_url=self.OFFICIAL_URL,
        )

    async def get_submission_status(
        self,
        external_reference_id: str | None,
    ) -> ExternalStatusResult:
        return ExternalStatusResult(
            provider_code="cpgrams",
            external_reference_id=external_reference_id,
            external_status="manual_verification_required",
            remarks="Track status directly on https://pgportal.gov.in/.",
            verification_status="citizen_provided" if external_reference_id else "unverified",
            tracking_url=self.OFFICIAL_URL,
            synced_at=datetime.now(UTC),
        )
