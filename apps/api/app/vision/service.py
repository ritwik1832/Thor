"""Orchestrating service for Phase 8 THOR Vision Intelligence Agent."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.vision.confidence import build_uncertainty_explanations, compute_overall_model_score
from app.vision.config import VisionConfig
from app.vision.evidence_analysis import (
    derive_environmental_signals,
    match_relevant_reported_issues,
)
from app.vision.gemini_vision import GeminiVisionProvider
from app.vision.image_preprocessing import sanitize_and_preprocess_image
from app.vision.schemas import LightingCondition, ValidatedImageInfo, VisionAssessment


class VisionIntelligenceService:
    """Executes validation -> EXIF stripping -> Gemini Vision -> uncertainty & risk checks."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        provider: GeminiVisionProvider | None = None,
        config: VisionConfig | None = None,
    ) -> None:
        self.settings = settings
        self.config = config or (
            VisionConfig(
                max_file_bytes=settings.max_vision_image_bytes,
                max_dimension_px=settings.max_vision_dimension,
            )
            if settings
            else VisionConfig()
        )
        self.provider = provider or GeminiVisionProvider(settings)

    def status(self) -> dict:
        configured = self.provider.is_configured
        return {
            "configured": configured,
            "vision_model": self.provider.model_name if configured else None,
            "photos_required": False,
            "supported_formats": ["image/jpeg", "image/png", "image/webp"],
            "max_file_bytes": self.config.max_file_bytes,
            "max_dimension_px": self.config.max_dimension_px,
            "exif_gps_stripped": True,
            "note": (
                "Vision model configured; outputs remain uncalibrated estimates requiring "
                "human review."
                if configured
                else (
                    "Gemini Vision API is not configured. Voice-only complaint registration "
                    "remains fully available."
                )
            ),
        }

    def validate_and_sanitize(
        self,
        image_bytes: bytes,
        *,
        owner_id: str,
        complaint_id: str | None = None,
    ) -> tuple[bytes, ValidatedImageInfo]:
        return sanitize_and_preprocess_image(
            image_bytes,
            owner_id=owner_id,
            complaint_id=complaint_id,
            config=self.config,
        )

    def analyze_complaint_photo(
        self,
        image_bytes: bytes,
        *,
        owner_id: str,
        complaint_id: str | None = None,
        citizen_statement: str | None = None,
        reported_categories: list[str] | None = None,
        lighting_hint: LightingCondition = "unknown",
    ) -> VisionAssessment:
        """Validate, sanitize (strip EXIF/GPS), and run multimodal Gemini Vision analysis."""
        sanitized_bytes, meta = self.validate_and_sanitize(
            image_bytes,
            owner_id=owner_id,
            complaint_id=complaint_id,
        )

        raw, model_id = self.provider.analyze_image(
            image_bytes=sanitized_bytes,
            mime_type=meta.mime_type,
            citizen_statement=citizen_statement,
            reported_categories=reported_categories,
            lighting_hint=lighting_hint,
        )

        lighting = raw.lighting_condition if raw.lighting_condition != "unknown" else lighting_hint
        uncertainties = build_uncertainty_explanations(
            categories=raw.detected_categories,
            findings=raw.observations,
            lighting_condition=lighting,
            low_confidence_threshold=self.config.low_confidence_threshold,
        )
        limitations = list(dict.fromkeys([*raw.limitations, *uncertainties]))
        env_signals = derive_environmental_signals(
            detected_categories=raw.detected_categories,
            observations=raw.observations,
            citizen_statement=citizen_statement,
        )
        relevant = match_relevant_reported_issues(
            detected_categories=raw.detected_categories,
            reported_categories=reported_categories,
        )

        return VisionAssessment(
            analysis_id=str(uuid.uuid4()),
            complaint_id=complaint_id,
            image_id=meta.image_id,
            storage_object_key=meta.storage_object_key,
            detected_categories=raw.detected_categories,
            observations=raw.observations,
            supporting_descriptions=[o.description for o in raw.observations],
            relevant_reported_issues=relevant,
            overall_model_score=compute_overall_model_score(raw.observations),
            uncertainty_explanations=uncertainties,
            limitations=limitations,
            environmental_signals=env_signals,
            lighting_condition=lighting,
            inspection_recommended=raw.inspection_recommended or bool(env_signals),
            model_identifier=model_id,
            processed_at=datetime.now(UTC),
            image_metadata=meta,
        )


def get_vision_service(settings: Settings = Depends(get_settings)) -> VisionIntelligenceService:
    """FastAPI dependency returning VisionIntelligenceService bound to current Settings."""
    return VisionIntelligenceService(settings)
