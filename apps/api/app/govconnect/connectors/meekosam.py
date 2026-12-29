"""MeeKosam / PGRS (Andhra Pradesh) assisted-portal connector."""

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


class MeeKosamConnector(GovernmentPortalConnector):
    """Official URL: https://meekosam.ap.gov.in/ (Assisted Portal Mode — no private API)."""

    OFFICIAL_URL = "https://meekosam.ap.gov.in/"

    def get_capabilities(self) -> PortalCapabilities:
        return PortalCapabilities(
            provider_code="meekosam",
            provider_name="MeeKosam / PGRS (Andhra Pradesh)",
            official_portal_url=self.OFFICIAL_URL,
            supported_department_codes=[12, 10],
            supported_categories=[
                "road_damage",
                "road-damage",
                "drinking_water",
                "drinking-water",
                "sanitation",
                "drainage",
                "garbage",
                "garbage-collection",
                "streetlight",
                "streetlights",
            ],
            integration_mode="assisted_portal",
            readiness_status="assisted_only",
            submission_available=False,
            status_lookup_available=False,
            webhook_available=False,
            auth_type="citizen_portal_login",
            required_citizen_fields=["description", "location_address"],
            notes=(
                "Assisted Portal Mode only. Citizen completes OTP/CAPTCHA/login on official site."
            ),
        )

    def validate_complaint(self, package: ComplaintPackage) -> ValidationOutcome:
        missing = []
        errors = []
        if not ((package.description_en or "").strip() or (package.description_te or "").strip()):
            missing.append("description")
            errors.append("Complaint description is required.")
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
            provider_code="meekosam",
            portal_name="MeeKosam / PGRS (Andhra Pradesh)",
            official_url=self.OFFICIAL_URL,
            integration_mode="assisted_portal",
            submission_status="awaiting_authorization",
            idempotency_key=idempotency_key,
            citizen_id=citizen_id,
            payload={
                "internal_reference": package.reference_code,
                "categories": package.categories,
                "description_en": package.description_en,
                "description_te": package.description_te,
                "location_address": package.location_address,
                "area_classification": package.area_classification,
            },
            assisted_instructions=[
                f"1. Open the official MeeKosam portal: {self.OFFICIAL_URL}",
                "2. Authenticate yourself and complete official OTP/CAPTCHA steps.",
                "3. Submit the prepared grievance details and save your official receipt number.",
                "4. Enter the official registration ID back into PRAJAVOICE 360 to track.",
            ],
        )

    async def submit_complaint(self, prepared: PreparedSubmission) -> SubmissionResult:
        return SubmissionResult(
            success=False,
            submission_status="awaiting_citizen_action",
            external_reference_id=None,
            verification_status="unverified",
            response_source="assisted_portal_handoff",
            message=(
                "MeeKosam operates in Assisted Portal Mode. "
                "Complete submission on the official website — no automated submission was made."
            ),
            is_simulated=False,
            official_tracking_url=self.OFFICIAL_URL,
        )

    async def get_submission_status(
        self,
        external_reference_id: str | None,
    ) -> ExternalStatusResult:
        return ExternalStatusResult(
            provider_code="meekosam",
            external_reference_id=external_reference_id,
            external_status="manual_verification_required",
            remarks="Verify grievance status directly on https://meekosam.ap.gov.in/.",
            verification_status="citizen_provided" if external_reference_id else "unverified",
            tracking_url=self.OFFICIAL_URL,
            synced_at=datetime.now(UTC),
        )
