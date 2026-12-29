"""FastAPI endpoints for Phase 9 Resolution Monitoring & Intelligent Escalation."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.security import AuthenticatedUser, get_current_user
from app.monitoring.lifecycle import InvalidLifecycleTransitionError
from app.monitoring.schemas import (
    DatasetMode,
    EscalationRecommendation,
    LifecycleTransitionRequest,
    MonitoringCaseAssessment,
    ReviewEscalationRequest,
)
from app.monitoring.service import ResolutionMonitoringService, get_monitoring_service

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


def _require_staff(user: AuthenticatedUser) -> None:
    if user.role not in ("officer", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Officer or administrator role required for resolution monitoring.",
        )


@router.get("/overview", summary="Get monitoring KPIs across all 8 lifecycle signals")
async def monitoring_overview(
    dataset: DatasetMode = Query(default="demo"),
    user: AuthenticatedUser = Depends(get_current_user),
    service: ResolutionMonitoringService = Depends(get_monitoring_service),
) -> dict:
    _require_staff(user)
    return service.get_overview(dataset=dataset)


@router.get(
    "/cases",
    response_model=list[MonitoringCaseAssessment],
    summary="List monitored complaint cases and detected SLA/evidence signals",
)
async def list_monitored_cases(
    dataset: DatasetMode = Query(default="demo"),
    user: AuthenticatedUser = Depends(get_current_user),
    service: ResolutionMonitoringService = Depends(get_monitoring_service),
) -> list[MonitoringCaseAssessment]:
    _require_staff(user)
    return service.list_assessments(dataset=dataset)


@router.post(
    "/cases/{case_id}/transition",
    summary="Execute a validated, audited complaint lifecycle transition (Officer/Admin)",
)
async def transition_case(
    case_id: str,
    payload: LifecycleTransitionRequest,
    dataset: DatasetMode = Query(default="demo"),
    user: AuthenticatedUser = Depends(get_current_user),
    service: ResolutionMonitoringService = Depends(get_monitoring_service),
) -> dict:
    _require_staff(user)
    try:
        result = service.transition_case(
            case_id,
            payload,
            dataset=dataset,
            actor_id=str(user.id),
            actor_role=user.role,
        )
    except InvalidLifecycleTransitionError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Case '{case_id}' not found in '{dataset}' dataset.",
        )
    assessment, audit_event = result
    return {
        "assessment": assessment.model_dump(mode="json"),
        "audit_event": audit_event.model_dump(mode="json"),
    }


@router.get(
    "/escalations",
    response_model=list[EscalationRecommendation],
    summary="List human-gated escalation recommendations (never auto-dispatched)",
)
async def list_escalations(
    dataset: DatasetMode = Query(default="demo"),
    user: AuthenticatedUser = Depends(get_current_user),
    service: ResolutionMonitoringService = Depends(get_monitoring_service),
) -> list[EscalationRecommendation]:
    _require_staff(user)
    return service.list_escalations(dataset=dataset)


@router.post(
    "/escalations/{rec_id}/review",
    response_model=EscalationRecommendation,
    summary="Approve or dismiss an escalation recommendation (Officer/Admin)",
)
async def review_escalation(
    rec_id: str,
    payload: ReviewEscalationRequest,
    dataset: DatasetMode = Query(default="demo"),
    user: AuthenticatedUser = Depends(get_current_user),
    service: ResolutionMonitoringService = Depends(get_monitoring_service),
) -> EscalationRecommendation:
    _require_staff(user)
    updated = service.review_escalation(rec_id, payload, dataset=dataset, reviewer_id=str(user.id))
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Escalation recommendation '{rec_id}' not found in '{dataset}' dataset.",
        )
    return updated
