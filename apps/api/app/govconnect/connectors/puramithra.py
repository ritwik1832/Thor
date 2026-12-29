"""Puramithra (AP Municipal Administration & Urban Development) assisted-portal connector."""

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


class PuramithraConnector(GovernmentPortalConnector):
    """Official URL: https://emunicipal.ap.gov.in/ (Assisted Portal Mode — no private API)."""

    OFFICIAL_URL = "https://emunicipal.ap.gov.in/"

    def get_capabilities(self) -> PortalCapabilities:
        return PortalCapabilities(
            provider_code="puramithra",
            provider_name="Puramithra (AP Municipal Administration)",
            official_portal_url=self.OFFICIAL_URL,
            supported_department_codes=[10],
            supported_categories=[
                "garbage",
                "garbage-collection",
                "drainage",
                "sewage",
                "road_damage",
                "road-damage",
                "streetlight",
                "streetlights",
                "drinking_water",
                "drinking-water",
                "sanitation",
            ],
            integration_mode="assisted_portal",
            readiness_status="assisted_only",
            submission_available=False,
            status_lookup_available=False,
            webhook_available=False,
            auth_type="citizen_portal_login",
            required_citizen_fields=["description", "location_address"],
            notes=(
                "No official third-party submission API is authorized yet. Operates strictly in "
                "Assisted Portal Mode (citizen completes login, OTP, CAPTCHA & submit directly)."
            ),
        )

    def validate_complaint(self, package: ComplaintPackage) -> ValidationOutcome:
        errors: list[str] = []
        missing: list[str] = []
        if not ((package.description_en or "").strip() or (package.description_te or "").strip()):
            missing.append("description")
            errors.append("Complaint description is required.")
        if not (package.location_address or "").strip() and (
            package.latitude is None or package.longitude is None
        ):
            missing.append("location")
            errors.append("Provide ward/street address or coordinates.")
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
            provider_code="puramithra",
            portal_name="Puramithra (AP Municipal Administration)",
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
                "coordinates": (
                    {"lat": package.latitude, "lng": package.longitude}
                    if package.latitude is not None and package.longitude is not None
                    else None
                ),
            },
            assisted_instructions=[
                f"1. Open the official Puramithra portal: {self.OFFICIAL_URL}",
                "2. Sign in yourself and complete any official OTP or CAPTCHA check.",
                "3. Paste the prepared complaint summary and attach photos.",
                "4. After official submission, return and record your registration ID.",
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
                "Puramithra has no authorized automated API configured. "
                "Complete submission directly on the official portal and record the reference ID."
            ),
            is_simulated=False,
            official_tracking_url=self.OFFICIAL_URL,
        )

    async def get_submission_status(
        self,
        external_reference_id: str | None,
    ) -> ExternalStatusResult:
        return ExternalStatusResult(
            provider_code="puramithra",
            external_reference_id=external_reference_id,
            external_status="manual_verification_required",
            remarks="Check live status directly on the official Puramithra portal.",
            verification_status="citizen_provided" if external_reference_id else "unverified",
            tracking_url=self.OFFICIAL_URL,
            synced_at=datetime.now(UTC),
        )
