"""Typed Pydantic schemas for Phase 8 multimodal vision intelligence."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

VisionCategory = Literal[
    "garbage",
    "drainage",
    "sewage",
    "drinking_water",
    "road_damage",
    "streetlight",
]
LightingCondition = Literal["daylight", "low_light", "night", "unknown"]
ReviewStatus = Literal["pending_review", "confirmed", "dismissed", "needs_reinspection"]


class ImageValidationError(ValueError):
    """Raised when an uploaded image fails security, magic-byte, or dimension validation."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class ValidatedImageInfo(BaseModel):
    image_id: str
    safe_filename: str
    storage_object_key: str
    mime_type: Literal["image/jpeg", "image/png", "image/webp"]
    format_name: Literal["JPEG", "PNG", "WEBP"]
    original_width_px: int
    original_height_px: int
    original_size_bytes: int
    sanitized_width_px: int
    sanitized_height_px: int
    sanitized_size_bytes: int
    sanitized_sha256: str
    exif_stripped: Literal[True] = True
    orientation_normalized: bool = False
    embedded_gps_removed: bool = False


class VisionFinding(BaseModel):
    finding: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=2, max_length=600)
    model_score: float = Field(ge=0.0, le=1.0)
    score_label: Literal["estimated_model_score"] = "estimated_model_score"


class GeminiVisionRawOutput(BaseModel):
    """Structured JSON schema requested directly from Gemini via `response_schema`."""

    detected_categories: list[VisionCategory] = Field(default_factory=list)
    observations: list[VisionFinding] = Field(default_factory=list)
    lighting_condition: LightingCondition = "unknown"
    limitations: list[str] = Field(default_factory=list)
    inspection_recommended: bool = True


class EnvironmentalVisualSignal(BaseModel):
    risk_category: Literal["public_health", "sanitation", "water_safety", "environmental"]
    risk_level: Literal["low", "moderate", "high", "critical"]
    evidence: list[str]
    explanation_en: str
    explanation_te: str
    is_medical_diagnosis: Literal[False] = False
    declares_outbreak: Literal[False] = False
    human_review_required: Literal[True] = True


class VisionAssessment(BaseModel):
    analysis_id: str
    complaint_id: str | None = None
    image_id: str
    storage_object_key: str
    detected_categories: list[VisionCategory] = Field(default_factory=list)
    observations: list[VisionFinding] = Field(default_factory=list)
    supporting_descriptions: list[str] = Field(default_factory=list)
    relevant_reported_issues: list[str] = Field(default_factory=list)
    overall_model_score: float | None = Field(default=None, ge=0.0, le=1.0)
    confidence_label: Literal["estimated_model_score"] = "estimated_model_score"
    confidence_note: str = (
        "Model scores are uncalibrated estimates from vision inference, "
        "not scientifically calibrated probabilities."
    )
    uncertainty_explanations: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    environmental_signals: list[EnvironmentalVisualSignal] = Field(default_factory=list)
    lighting_condition: LightingCondition = "unknown"
    inspection_recommended: bool = True
    model_identifier: str
    processed_at: datetime
    human_review_required: Literal[True] = True
    human_review_status: ReviewStatus = "pending_review"
    is_medical_diagnosis: Literal[False] = False
    declares_outbreak: Literal[False] = False
    exif_stripped: Literal[True] = True
    image_metadata: ValidatedImageInfo


class BeforeAfterComparison(BaseModel):
    complaint_id: str
    before_analysis_id: str
    after_analysis_id: str
    before_categories: list[str]
    after_categories: list[str]
    resolved_category_candidates: list[str]
    persistent_category_candidates: list[str]
    summary_en: str
    summary_te: str
    can_mark_resolved: bool
    human_review_required: Literal[True] = True
    officer_confirmed: bool = False
    limitations: list[str]
