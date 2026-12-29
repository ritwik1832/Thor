"""Admin-only Hackathon Demo Control Center endpoints (/api/v1/demo-control/*)."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status

from app.community.service import CommunityIntelligenceService, get_community_service
from app.core.config import Settings, get_settings
from app.core.security import AuthenticatedUser, get_current_user
from app.govconnect.service import GovConnectService, get_govconnect_service
from app.model_lab.service import ModelLabService, get_model_lab_service
from app.monitoring.service import (
    ResolutionMonitoringService,
    _build_demo_cases,
    get_monitoring_service,
)
from app.vision.service import VisionIntelligenceService, get_vision_service

router = APIRouter(prefix="/demo-control", tags=["demo-control"])


def _require_admin(user: AuthenticatedUser) -> None:
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator role required for demonstration control operations.",
        )


@router.get("/status", summary="Inspect readiness of all demo & live services (Admin ONLY)")
async def demo_status(
    user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    gov: GovConnectService = Depends(get_govconnect_service),
    community: CommunityIntelligenceService = Depends(get_community_service),
    monitoring: ResolutionMonitoringService = Depends(get_monitoring_service),
    vision: VisionIntelligenceService = Depends(get_vision_service),
) -> dict:
    _require_admin(user)
    return {
        "govconnect_mode": "mock",
        "is_simulated": True,
        "services": {
            "supabase_configured": settings.supabase_configured,
            "gemini_configured": settings.gemini_configured,
            "sarvam_stt_configured": settings.sarvam_stt_configured,
            "sarvam_tts_configured": settings.sarvam_tts_configured,
            "sarvam_tts_speakers_set": bool(
                (settings.sarvam_tts_telugu_speaker or "").strip()
                and (settings.sarvam_tts_english_speaker or "").strip()
            ),
            "vision_configured": vision.status()["configured"],
            "fine_tuning_enabled": settings.enable_fine_tuning,
        },
        "demo_state": {
            "govconnect_providers": len(gov.list_providers()),
            "community_overview": community.get_overview(dataset="demo").model_dump(mode="json"),
            "monitoring_overview": monitoring.get_overview(dataset="demo"),
        },
        "checked_at": datetime.now(UTC).isoformat(),
    }


@router.post("/reset", summary="Reset synthetic hackathon demonstration datasets (Admin ONLY)")
async def reset_demo_state(
    user: AuthenticatedUser = Depends(get_current_user),
    gov: GovConnectService = Depends(get_govconnect_service),
    community: CommunityIntelligenceService = Depends(get_community_service),
    monitoring: ResolutionMonitoringService = Depends(get_monitoring_service),
) -> dict:
    _require_admin(user)
    gov.reset_demo_state()
    community._cluster_reviews.clear()
    now = datetime.now(UTC)
    monitoring._demo_cases = {c.case_id: c for c in _build_demo_cases(now)}
    monitoring._audit_log = [ev for ev in monitoring._audit_log if not ev.is_simulated]
    monitoring._review_state.clear()
    return {
        "reset": True,
        "is_simulated": True,
        "reset_by": str(user.id),
        "reset_at": now.isoformat(),
        "note": "All simulated demo records reset to clean starting state; live data untouched.",
    }


@router.get("/export-report", summary="Export honest hackathon readiness snapshot (Admin ONLY)")
async def export_demo_report(
    user: AuthenticatedUser = Depends(get_current_user),
    community: CommunityIntelligenceService = Depends(get_community_service),
    monitoring: ResolutionMonitoringService = Depends(get_monitoring_service),
    lab: ModelLabService = Depends(get_model_lab_service),
) -> dict:
    _require_admin(user)
    ev = lab.run_evaluation()
    return {
        "project": "PRAJAVOICE 360 (Team Thor)",
        "generated_at": datetime.now(UTC).isoformat(),
        "is_simulated": True,
        "community_demo_overview": community.get_overview(dataset="demo").model_dump(mode="json"),
        "monitoring_demo_overview": monitoring.get_overview(dataset="demo"),
        "baseline_evaluation": ev.model_dump(mode="json"),
        "disclaimer": (
            "Synthetic demonstration data only. Official government portal APIs are not "
            "connected; all GOVCONNECT submissions are simulated DEMO records."
        ),
    }
