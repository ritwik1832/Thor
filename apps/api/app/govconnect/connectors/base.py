"""Abstract GovernmentPortalConnector contract for GOVCONNECT 360."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.govconnect.schemas import (
    ComplaintPackage,
    ExternalStatusResult,
    NormalizedStatusEvent,
    PortalCapabilities,
    PreparedSubmission,
    SubmissionResult,
    ValidationOutcome,
)


class GovernmentPortalConnector(ABC):
    """Base contract for official API, assisted portal, and sandbox connectors."""

    @abstractmethod
    def get_capabilities(self) -> PortalCapabilities:
        """Declare provider metadata, supported domains, and honest readiness status."""

    @abstractmethod
    def validate_complaint(self, package: ComplaintPackage) -> ValidationOutcome:
        """Validate complaint eligibility and required fields for this portal."""

    @abstractmethod
    def prepare_submission(
        self,
        package: ComplaintPackage,
        *,
        submission_id: str,
        idempotency_key: str,
        citizen_id: str,
    ) -> PreparedSubmission:
        """Build a sanitized portal-specific submission package (no secrets, no auto-submit)."""

    @abstractmethod
    async def submit_complaint(self, prepared: PreparedSubmission) -> SubmissionResult:
        """Execute an authorized submission or return honest assisted/unavailable outcome."""

    @abstractmethod
    async def get_submission_status(
        self,
        external_reference_id: str | None,
    ) -> ExternalStatusResult:
        """Retrieve status when supported, or return manual tracking guidance."""

    def receive_status_event(
        self,
        payload: dict,
        *,
        signature_verified: bool,
    ) -> NormalizedStatusEvent | None:
        """Optional webhook event normalizer."""
        return None
