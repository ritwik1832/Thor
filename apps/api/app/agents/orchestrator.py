"""Durable LangGraph orchestrator coordinating all 8 THOR agents + GovConnect interrupt."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from app.agents.action_planning import run_action_planning
from app.agents.community_intelligence import run_community_intelligence
from app.agents.government_integration import run_government_destination_selection
from app.agents.issue_understanding import run_issue_understanding
from app.agents.jurisdiction_agent import run_jurisdiction_lookup
from app.agents.public_health_risk import run_public_health_risk, should_run_health_agent
from app.agents.resolution_monitoring import run_resolution_monitoring
from app.agents.schemas import (
    ActionPlanOutput,
    ExistingComplaintSample,
    ExtractedIssue,
    HealthRiskOutput,
    JurisdictionOutput,
    ThorWorkflowState,
    VoiceContextInput,
)
from app.agents.voice_intelligence import run_voice_intelligence
from app.govconnect.config import SANDBOX_LABEL
from app.govconnect.registry import GovConnectRegistry, get_default_registry
from app.services.llm_service import GeminiLlmService


def build_thor_graph(
    *,
    llm_service: GeminiLlmService | None = None,
    postgis_lookup: Callable[[float, float], list[dict[str, Any]]] | None = None,
    existing_complaints: list[ExistingComplaintSample] | None = None,
    registry: GovConnectRegistry | None = None,
    checkpointer: Any = None,
):
    """Compile the conditional 8-agent LangGraph workflow with human-consent interrupt."""
    gov_registry = registry or get_default_registry()

    def voice_context_node(state: ThorWorkflowState) -> dict:
        out = run_voice_intelligence(
            VoiceContextInput(
                transcript=state["transcript"],
                detected_language=state.get("detected_language", "auto"),
                latitude=state.get("latitude"),
                longitude=state.get("longitude"),
                location_hint=state.get("location_hint"),
                area_hint=state.get("area_hint", "unknown"),  # type: ignore[arg-type]
            )
        )
        return {
            "voice_context": out.model_dump(),
            "detected_language": out.detected_language,
            "trace": [*state.get("trace", []), "voice_context"],
        }

    def issue_extraction_node(state: ThorWorkflowState) -> dict:
        out = run_issue_understanding(state["transcript"], llm_service=llm_service)
        return {
            "issue_extraction": out.model_dump(),
            "trace": [*state.get("trace", []), "issue_extraction"],
        }

    def location_validation_node(state: ThorWorkflowState) -> dict:
        return {"trace": [*state.get("trace", []), "location_validation"]}

    def jurisdiction_node(state: ThorWorkflowState) -> dict:
        raw_issues = state.get("issue_extraction", {}).get("issues", [])
        issues = [ExtractedIssue.model_validate(i) for i in raw_issues]
        out = run_jurisdiction_lookup(
            issues=issues,
            latitude=state.get("latitude"),
            longitude=state.get("longitude"),
            area_hint=state.get("area_hint", "unknown"),  # type: ignore[arg-type]
            postgis_lookup=postgis_lookup,
        )
        return {
            "jurisdiction": out.model_dump(),
            "trace": [*state.get("trace", []), "jurisdiction_identification"],
        }

    def duplicate_detection_node(state: ThorWorkflowState) -> dict:
        raw_issues = state.get("issue_extraction", {}).get("issues", [])
        cats = [str(i.get("category", "")) for i in raw_issues if i.get("category")]
        out = run_community_intelligence(
            description=state["transcript"],
            categories=cats,
            latitude=state.get("latitude"),
            longitude=state.get("longitude"),
            existing_complaints=existing_complaints,
        )
        return {
            "community_insights": out.model_dump(),
            "trace": [*state.get("trace", []), "duplicate_detection"],
        }

    def health_risk_route(state: ThorWorkflowState) -> str:
        raw_issues = state.get("issue_extraction", {}).get("issues", [])
        issues = [ExtractedIssue.model_validate(i) for i in raw_issues]
        if should_run_health_agent(issues, state["transcript"]):
            return "health_risk_assessment"
        return "action_planning"

    def health_risk_node(state: ThorWorkflowState) -> dict:
        raw_issues = state.get("issue_extraction", {}).get("issues", [])
        issues = [ExtractedIssue.model_validate(i) for i in raw_issues]
        out = run_public_health_risk(issues=issues, transcript=state["transcript"])
        return {
            "health_risk": out.model_dump(),
            "trace": [*state.get("trace", []), "health_risk_assessment"],
        }

    def action_planning_node(state: ThorWorkflowState) -> dict:
        jurisdiction = JurisdictionOutput.model_validate(state["jurisdiction"])
        health_raw = state.get("health_risk") or {
            "triggered": False,
            "signals": [],
            "inspection_recommended": False,
        }
        health = HealthRiskOutput.model_validate(health_raw)
        out = run_action_planning(jurisdiction=jurisdiction, health_risk=health)
        return {
            "action_plan": out.model_dump(),
            "trace": [*state.get("trace", []), "action_planning"],
        }

    def destination_node(state: ThorWorkflowState) -> dict:
        jurisdiction = JurisdictionOutput.model_validate(state["jurisdiction"])
        out = run_government_destination_selection(
            jurisdiction=jurisdiction,
            include_sandbox=bool(state.get("request_sandbox_submission", False)),
            registry=gov_registry,
        )
        return {
            "gov_destinations": out.model_dump(),
            "trace": [*state.get("trace", []), "government_destination_selection"],
        }

    def consent_gate_route(state: ThorWorkflowState) -> str:
        if state.get("request_sandbox_submission"):
            return "citizen_review_and_consent"
        return "voice_response"

    def citizen_review_node(state: ThorWorkflowState) -> dict:
        # Real LangGraph interrupt — pauses execution until citizen responds via Command(resume=...)
        decision = interrupt(
            {
                "question": (
                    "Do you authorize submitting this complaint package to the sandbox demo?"
                ),
                "destinations": state.get("gov_destinations", {}).get("destinations", []),
                "requires_explicit_consent": True,
            }
        )
        approved = bool(isinstance(decision, dict) and decision.get("consent_given"))
        return {
            "citizen_consent": {"consent_given": approved},
            "trace": [*state.get("trace", []), "citizen_review_and_consent"],
        }

    def authorization_check_node(state: ThorWorkflowState) -> dict:
        approved = bool((state.get("citizen_consent") or {}).get("consent_given"))
        return {
            "authorization_passed": approved,
            "trace": [*state.get("trace", []), "authorization_check"],
        }

    def submission_route(state: ThorWorkflowState) -> str:
        return "govconnect_submission" if state.get("authorization_passed") else "voice_response"

    def govconnect_submission_node(state: ThorWorkflowState) -> dict:
        sim_ref = f"SIM-PV-{uuid.uuid4().hex[:8].upper()}"
        return {
            "submission_result": {
                "submitted": True,
                "is_simulated": True,
                "label": SANDBOX_LABEL,
                "external_reference_id": sim_ref,
                "verification_status": "simulated_demo",
            },
            "trace": [*state.get("trace", []), "govconnect_submission"],
        }

    def status_monitoring_node(state: ThorWorkflowState) -> dict:
        out = run_resolution_monitoring(days_open=0, sla_days=7, officer_confirmed=False)
        return {
            "status_monitoring": out.model_dump(),
            "trace": [*state.get("trace", []), "external_status_monitoring"],
        }

    def voice_response_node(state: ThorWorkflowState) -> dict:
        issues_count = len(state.get("issue_extraction", {}).get("issues", []))
        action_count = len(state.get("action_plan", {}).get("recommended_actions", []))
        sub = state.get("submission_result")
        if sub and sub.get("is_simulated"):
            ref = sub.get("external_reference_id")
            en = f"Identified {issues_count} issue(s). {SANDBOX_LABEL}. Simulated reference: {ref}."
            te = (
                f"{issues_count} సమస్యలు గుర్తించబడ్డాయి. ఇది డెమో మాత్రమే — ప్రభుత్వానికి సమర్పించబడలేదు. "
                f"సిమ్యులేటెడ్ రిఫరెన్స్: {ref}."
            )
        else:
            en = (
                f"Identified {issues_count} issue(s) and prepared {action_count} "
                "draft recommendation(s) pending human officer approval and citizen confirmation."
            )
            te = (
                f"{issues_count} సమస్యలు గుర్తించబడి, అధికారి ఆమోదం కోసం {action_count} "
                "సిఫార్సు చర్యలు సిద్ధం చేయబడ్డాయి."
            )
        # Validate action plan shape cleanly
        if state.get("action_plan"):
            ActionPlanOutput.model_validate(state["action_plan"])
        return {
            "voice_response_en": en,
            "voice_response_te": te,
            "trace": [*state.get("trace", []), "voice_response"],
        }

    graph = StateGraph(ThorWorkflowState)
    graph.add_node("voice_context", voice_context_node)
    graph.add_node("issue_extraction", issue_extraction_node)
    graph.add_node("location_validation", location_validation_node)
    graph.add_node("jurisdiction_identification", jurisdiction_node)
    graph.add_node("duplicate_detection", duplicate_detection_node)
    graph.add_node("health_risk_assessment", health_risk_node)
    graph.add_node("action_planning", action_planning_node)
    graph.add_node("government_destination_selection", destination_node)
    graph.add_node("citizen_review_and_consent", citizen_review_node)
    graph.add_node("authorization_check", authorization_check_node)
    graph.add_node("govconnect_submission", govconnect_submission_node)
    graph.add_node("external_status_monitoring", status_monitoring_node)
    graph.add_node("voice_response", voice_response_node)

    graph.add_edge(START, "voice_context")
    graph.add_edge("voice_context", "issue_extraction")
    graph.add_edge("issue_extraction", "location_validation")
    graph.add_edge("location_validation", "jurisdiction_identification")
    graph.add_edge("jurisdiction_identification", "duplicate_detection")
    graph.add_conditional_edges("duplicate_detection", health_risk_route)
    graph.add_edge("health_risk_assessment", "action_planning")
    graph.add_edge("action_planning", "government_destination_selection")
    graph.add_conditional_edges("government_destination_selection", consent_gate_route)
    graph.add_edge("citizen_review_and_consent", "authorization_check")
    graph.add_conditional_edges("authorization_check", submission_route)
    graph.add_edge("govconnect_submission", "external_status_monitoring")
    graph.add_edge("external_status_monitoring", "voice_response")
    graph.add_edge("voice_response", END)

    return graph.compile(checkpointer=checkpointer or MemorySaver())


def resume_thor_workflow(graph: Any, thread_id: str, consent_given: bool) -> dict:
    """Resume an interrupted workflow cleanly with explicit citizen consent."""
    return graph.invoke(
        Command(resume={"consent_given": consent_given}),
        config={"configurable": {"thread_id": thread_id}},
    )
