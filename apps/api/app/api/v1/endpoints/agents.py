"""FastAPI endpoints for the 8-agent THOR LangGraph orchestrator."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from app.agents.action_planning import run_action_planning
from app.agents.orchestrator import build_thor_graph
from app.agents.schemas import (
    AreaType,
    HealthRiskOutput,
    JurisdictionOutput,
)
from app.core.config import Settings, get_settings
from app.core.security import AuthenticatedUser, get_current_user
from app.services.llm_service import GeminiLlmService

router = APIRouter(prefix="/agents", tags=["agents"])

# In-memory run registry scoped by owner_id (safe zero-PII run summaries)
_RUNS: dict[str, dict[str, Any]] = {}


class AnalyzeComplaintRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    transcript: str = Field(min_length=1, max_length=8000)
    detected_language: str = "auto"
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    location_hint: str | None = Field(default=None, max_length=240)
    area_hint: AreaType = "unknown"
    request_sandbox_submission: bool = False


class PrepareActionsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jurisdiction: JurisdictionOutput
    health_risk: HealthRiskOutput = Field(default_factory=HealthRiskOutput)


@router.post("/analyze-complaint", summary="Run 8-agent THOR LangGraph analysis")
async def analyze_complaint(
    payload: AnalyzeComplaintRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    run_id = str(uuid.uuid4())
    thread_id = f"thor-{run_id}"
    llm = GeminiLlmService(settings)
    graph = build_thor_graph(llm_service=llm)
    config = {"configurable": {"thread_id": thread_id}}

    state_input = {
        "thread_id": thread_id,
        "run_id": run_id,
        "transcript": payload.transcript,
        "detected_language": payload.detected_language,
        "latitude": payload.latitude,
        "longitude": payload.longitude,
        "location_hint": payload.location_hint,
        "area_hint": payload.area_hint,
        "request_sandbox_submission": payload.request_sandbox_submission,
        "trace": [],
    }

    result = graph.invoke(state_input, config=config)
    snapshot = graph.get_state(config)
    is_interrupted = bool(snapshot.next)

    record = {
        "run_id": run_id,
        "thread_id": thread_id,
        "owner_id": str(user.id),
        "status": "awaiting_citizen_consent" if is_interrupted else "completed",
        "trace": result.get("trace", []),
        "voice_context": result.get("voice_context"),
        "issue_extraction": result.get("issue_extraction"),
        "jurisdiction": result.get("jurisdiction"),
        "community_insights": result.get("community_insights"),
        "health_risk": result.get("health_risk"),
        "action_plan": result.get("action_plan"),
        "gov_destinations": result.get("gov_destinations"),
        "submission_result": result.get("submission_result"),
        "voice_response_en": result.get("voice_response_en"),
        "voice_response_te": result.get("voice_response_te"),
        "approval_required": True,
    }
    _RUNS[run_id] = record
    return {k: v for k, v in record.items() if k != "owner_id"}


@router.post("/prepare-actions", summary="Generate human-approval-gated action recommendations")
async def prepare_actions(
    payload: PrepareActionsRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, Any]:
    _ = user
    plan = run_action_planning(
        jurisdiction=payload.jurisdiction,
        health_risk=payload.health_risk,
    )
    return plan.model_dump()


@router.get("/runs/{run_id}", summary="Retrieve THOR workflow run state")
async def get_agent_run(
    run_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, Any]:
    record = _RUNS.get(run_id)
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found.")
    if user.role not in ("officer", "admin") and record["owner_id"] != str(user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    return {k: v for k, v in record.items() if k != "owner_id"}
