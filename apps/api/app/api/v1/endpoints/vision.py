"""FastAPI endpoints for Phase 8 optional multimodal photo validation & vision analysis."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel

from app.core.security import AuthenticatedUser, get_current_user
from app.vision.comparison import compare_before_after_assessments
from app.vision.gemini_vision import VisionNotConfiguredError, VisionProviderError
from app.vision.schemas import (
    BeforeAfterComparison,
    ImageValidationError,
    LightingCondition,
    ValidatedImageInfo,
    VisionAssessment,
)
from app.vision.service import VisionIntelligenceService, get_vision_service

router = APIRouter(prefix="/vision", tags=["vision"])


class CompareEvidenceRequest(BaseModel):
    complaint_id: str
    before_assessment: VisionAssessment
    after_assessment: VisionAssessment
    officer_confirmed: bool = False


@router.get(
    "/status",
    summary="Report honest readiness status of the optional Gemini Vision service",
)
async def vision_status(
    service: VisionIntelligenceService = Depends(get_vision_service),
) -> dict:
    return service.status()


@router.post(
    "/validate-image",
    response_model=ValidatedImageInfo,
    summary="Validate optional citizen photo, normalize orientation, and strip EXIF/GPS metadata",
)
async def validate_image(
    file: UploadFile = File(...),
    complaint_id: str | None = Form(default=None),
    user: AuthenticatedUser = Depends(get_current_user),
    service: VisionIntelligenceService = Depends(get_vision_service),
) -> ValidatedImageInfo:
    raw = await file.read(service.config.max_file_bytes + 1)
    try:
        _, meta = service.validate_and_sanitize(
            raw,
            owner_id=str(user.id),
            complaint_id=complaint_id,
        )
    except ImageValidationError as exc:
        code = (
            status.HTTP_413_CONTENT_TOO_LARGE
            if exc.code == "file_too_large"
            else status.HTTP_422_UNPROCESSABLE_CONTENT
        )
        raise HTTPException(status_code=code, detail=exc.message) from exc
    return meta


@router.post(
    "/analyze",
    response_model=VisionAssessment,
    summary="Run optional multimodal Gemini Vision assessment (never fakes results)",
)
async def analyze_image(
    file: UploadFile = File(...),
    complaint_id: str | None = Form(default=None),
    citizen_statement: str | None = Form(default=None),
    reported_categories: str | None = Form(default=None),
    lighting_hint: LightingCondition = Form(default="unknown"),
    user: AuthenticatedUser = Depends(get_current_user),
    service: VisionIntelligenceService = Depends(get_vision_service),
) -> VisionAssessment:
    raw = await file.read(service.config.max_file_bytes + 1)
    cats = (
        [c.strip() for c in reported_categories.split(",") if c.strip()]
        if reported_categories
        else None
    )
    try:
        return service.analyze_complaint_photo(
            raw,
            owner_id=str(user.id),
            complaint_id=complaint_id,
            citizen_statement=citizen_statement,
            reported_categories=cats,
            lighting_hint=lighting_hint,
        )
    except ImageValidationError as exc:
        code = (
            status.HTTP_413_CONTENT_TOO_LARGE
            if exc.code == "file_too_large"
            else status.HTTP_422_UNPROCESSABLE_CONTENT
        )
        raise HTTPException(status_code=code, detail=exc.message) from exc
    except VisionNotConfiguredError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except VisionProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc


@router.post(
    "/compare",
    response_model=BeforeAfterComparison,
    summary="Compare before-and-after vision evidence (Officer/Admin ONLY)",
)
async def compare_evidence(
    payload: CompareEvidenceRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> BeforeAfterComparison:
    if user.role not in ("officer", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Officer or administrator role required to compare evidence.",
        )
    return compare_before_after_assessments(
        complaint_id=payload.complaint_id,
        before=payload.before_assessment,
        after=payload.after_assessment,
        officer_confirmed=payload.officer_confirmed,
    )
