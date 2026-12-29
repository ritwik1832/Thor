"""Complaint, multi-issue, status history, and evidence validation schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.entities import (
    AreaClassification,
    ComplaintStatus,
    EvidenceStage,
    IssueStatus,
    PriorityLevel,
    SourceChannel,
    TranscriptLanguage,
)


class ComplaintIssueCreate(BaseModel):
    """An individual problem reported within a parent complaint."""

    model_config = ConfigDict(extra="forbid")

    category_label: str = Field(min_length=2, max_length=80)
    service_id: UUID | None = None
    department_id: UUID | None = None
    summary_en: str | None = Field(default=None, max_length=1000)
    summary_te: str | None = Field(default=None, max_length=1000)
    severity: PriorityLevel = "medium"

    @model_validator(mode="after")
    def require_summary(self) -> "ComplaintIssueCreate":
        if not ((self.summary_en or "").strip() or (self.summary_te or "").strip()):
            raise ValueError("Each issue must include summary_en or summary_te.")
        return self


class ComplaintIssueResponse(BaseModel):
    """Persisted issue under a complaint."""

    id: UUID
    complaint_id: UUID
    issue_number: int
    service_id: UUID | None = None
    department_id: UUID | None = None
    category_label: str
    summary_en: str | None = None
    summary_te: str | None = None
    severity: PriorityLevel
    status: IssueStatus
    is_ai_extracted: bool = False
    extraction_confidence: float | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ComplaintCreateRequest(BaseModel):
    """Validated complaint creation payload (citizens cannot spoof status/owner/role)."""

    model_config = ConfigDict(extra="forbid")

    title_en: str | None = Field(default=None, max_length=240)
    title_te: str | None = Field(default=None, max_length=240)
    description_en: str | None = Field(default=None, max_length=4000)
    description_te: str | None = Field(default=None, max_length=4000)
    original_transcript: str | None = Field(default=None, max_length=8000)
    original_language: TranscriptLanguage = "en"
    structured_categories: list[str] = Field(default_factory=list, max_length=20)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    location_address: str | None = Field(default=None, max_length=500)
    area_classification: AreaClassification = "unknown"
    primary_department_id: UUID | None = None
    source_channel: SourceChannel = "web"
    voice_session_id: UUID | None = None
    issues: list[ComplaintIssueCreate] = Field(default_factory=list, max_length=25)

    @model_validator(mode="after")
    def validate_pair_and_content(self) -> "ComplaintCreateRequest":
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Both latitude and longitude must be provided together.")
        has_content = any(
            bool((value or "").strip())
            for value in (self.description_en, self.description_te, self.original_transcript)
        )
        if not has_content:
            raise ValueError(
                "At least one of description_en, description_te, "
                "or original_transcript is required."
            )
        return self


class ComplaintResponse(BaseModel):
    """Complaint response with optional nested issues."""

    id: UUID
    reference_code: str
    citizen_id: UUID
    title_en: str | None = None
    title_te: str | None = None
    description_en: str | None = None
    description_te: str | None = None
    original_transcript: str | None = None
    original_language: TranscriptLanguage
    structured_categories: list[str] = Field(default_factory=list)
    latitude: float | None = None
    longitude: float | None = None
    location_address: str | None = None
    area_classification: AreaClassification
    jurisdiction_id: UUID | None = None
    primary_department_id: UUID | None = None
    source_channel: SourceChannel
    priority: PriorityLevel
    status: ComplaintStatus
    created_at: datetime | None = None
    updated_at: datetime | None = None
    issues: list[ComplaintIssueResponse] = Field(default_factory=list)


class ComplaintHistoryItem(BaseModel):
    """Timeline entry for a complaint."""

    id: UUID
    complaint_id: UUID
    actor_type: str
    event_type: str
    from_status: str | None = None
    to_status: str | None = None
    message_en: str | None = None
    message_te: str | None = None
    is_citizen_visible: bool = True
    created_at: datetime | None = None


class ComplaintStatusResponse(BaseModel):
    """Current status and citizen/officer-visible timeline."""

    complaint_id: UUID
    reference_code: str
    status: ComplaintStatus
    priority: PriorityLevel
    jurisdiction_id: UUID | None = None
    primary_department_id: UUID | None = None
    updated_at: datetime | None = None
    history: list[ComplaintHistoryItem] = Field(default_factory=list)


class EvidenceValidationRequest(BaseModel):
    """Request to validate evidence file metadata and compute safe private storage path."""

    model_config = ConfigDict(extra="forbid")

    filename: str = Field(min_length=1, max_length=255)
    mime_type: str = Field(min_length=3, max_length=100)
    file_size_bytes: int = Field(gt=0)
    evidence_stage: EvidenceStage = "before"


class EvidenceValidationResponse(BaseModel):
    """Validated private storage upload target metadata."""

    bucket: str
    storage_path: str
    evidence_stage: EvidenceStage
    mime_type: str
    file_size_bytes: int
    is_public: bool = False
