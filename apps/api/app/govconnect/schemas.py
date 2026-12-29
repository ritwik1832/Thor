"""Unified Pydantic schemas for GOVCONNECT 360 connectors, submissions & tracking."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

IntegrationMode = Literal["official_api", "assisted_portal", "sandbox"]
ReadinessStatus = Literal[
    "connected",
    "not_configured",
    "assisted_only",
    "sandbox_only",
    "disabled",
]
SubmissionStatus = Literal[
    "prepared",
    "awaiting_authorization",
    "awaiting_citizen_action",
    "submitted",
    "status_synchronized",
    "manual_verification_required",
    "failed",
    "cancelled",
]
VerificationStatus = Literal[
    "unverified",
    "simulated_demo",
    "citizen_provided",
    "manually_verified",
    "official_api_confirmed",
]


class PortalCapabilities(BaseModel):
    provider_code: str
    provider_name: str
    official_portal_url: str
    supported_department_codes: list[int]
    supported_categories: list[str]
    integration_mode: IntegrationMode
    readiness_status: ReadinessStatus
    submission_available: bool
    status_lookup_available: bool
    webhook_available: bool
    auth_type: str
    required_citizen_fields: list[str] = Field(default_factory=list)
    supported_attachment_types: list[str] = Field(
        default_factory=lambda: ["image/jpeg", "image/png", "image/webp", "application/pdf"]
    )
    notes: str | None = None


class ComplaintPackage(BaseModel):
    """Normalized internal complaint payload ready for portal validation/handoff."""

    model_config = ConfigDict(extra="forbid")

    complaint_id: str
    reference_code: str
    categories: list[str] = Field(min_length=1)
    department_code: int
    description_en: str | None = None
    description_te: str | None = None
    location_address: str | None = None
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    area_classification: Literal["urban", "rural", "unknown"] = "unknown"


class ValidationOutcome(BaseModel):
    valid: bool
    errors: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)


class PreparedSubmission(BaseModel):
    submission_id: str
    complaint_id: str
    provider_code: str
    portal_name: str
    official_url: str
    integration_mode: IntegrationMode
    submission_status: SubmissionStatus
    idempotency_key: str
    payload: dict[str, Any] = Field(default_factory=dict)
    assisted_instructions: list[str] = Field(default_factory=list)
    consent_given: bool = False
    consent_at: datetime | None = None
    citizen_id: str
    is_simulated: bool = False
    label: str | None = None
    external_reference_id: str | None = None
    verification_status: VerificationStatus = "unverified"
    external_status: str | None = None
    external_remarks: str | None = None
    submitted_at: datetime | None = None
    last_synced_at: datetime | None = None


class SubmissionResult(BaseModel):
    success: bool
    submission_status: SubmissionStatus
    external_reference_id: str | None = None
    verification_status: VerificationStatus
    response_source: str
    message: str
    is_simulated: bool = False
    label: str | None = None
    official_tracking_url: str | None = None
    submitted_at: datetime | None = None
    raw_summary: dict[str, Any] = Field(default_factory=dict)


class ExternalStatusResult(BaseModel):
    provider_code: str
    external_reference_id: str | None = None
    external_status: str
    remarks: str | None = None
    verification_status: VerificationStatus
    is_simulated: bool = False
    label: str | None = None
    tracking_url: str | None = None
    synced_at: datetime


class NormalizedStatusEvent(BaseModel):
    provider_code: str
    external_reference_id: str
    external_status: str
    remarks: str | None = None
    event_source: Literal[
        "official_webhook",
        "official_poll",
        "citizen_manual",
        "officer_manual",
        "sandbox_event",
        "mock_progression",
    ]
    signature_verified: bool = False
    is_simulated: bool = False
    event_timestamp: datetime
