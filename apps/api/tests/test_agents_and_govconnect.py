"""Comprehensive tests for all 8 THOR agents, LangGraph orchestrator, and GOVCONNECT 360."""

from __future__ import annotations

import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.agents.action_planning import run_action_planning
from app.agents.community_intelligence import run_community_intelligence
from app.agents.government_integration import run_government_destination_selection
from app.agents.issue_understanding import run_issue_understanding
from app.agents.jurisdiction_agent import run_jurisdiction_lookup
from app.agents.orchestrator import build_thor_graph, resume_thor_workflow
from app.agents.public_health_risk import run_public_health_risk
from app.agents.resolution_monitoring import run_resolution_monitoring
from app.agents.schemas import (
    ExistingComplaintSample,
    ExtractedIssue,
    VoiceContextInput,
)
from app.agents.voice_intelligence import run_voice_intelligence
from app.core.config import Settings, get_settings
from app.core.database import SupabaseClient, get_supabase_client
from app.govconnect.config import SANDBOX_LABEL
from app.govconnect.connectors.sandbox import SandboxConnector
from app.govconnect.schemas import ComplaintPackage
from app.govconnect.service import GovConnectService
from app.govconnect.submission.consent import ConsentRequiredError
from app.govconnect.tracking.webhook_handler import (
    compute_webhook_signature,
    verify_webhook_signature,
)
from app.main import create_app

CITIZEN_A = "11111111-1111-4111-8111-111111111111"
CITIZEN_B = "22222222-2222-4222-8222-222222222222"


def _demo_transcript() -> str:
    return (
        "Our village has blocked drainage, garbage has not been collected for three days, "
        "and the streetlight near the school is not working."
    )


def test_agent1_voice_intelligence_and_telugu_preservation() -> None:
    en_out = run_voice_intelligence(VoiceContextInput(transcript=_demo_transcript()))
    assert "location" in en_out.missing_fields
    assert en_out.follow_up_questions_en
    assert en_out.original_transcript == _demo_transcript()

    te_text = "మా ఊరిలో డ్రైనేజీ బ్లాక్ అయింది. మూడు రోజులుగా చెత్త కూడా తీసుకెళ్లలేదు."
    te_out = run_voice_intelligence(VoiceContextInput(transcript=te_text))
    assert te_out.detected_language == "te-IN"
    assert te_out.original_transcript == te_text
    assert te_out.follow_up_questions_te


def test_agent2_issue_understanding_extracts_multiple_issues() -> None:
    out = run_issue_understanding(_demo_transcript())
    cats = {i.category for i in out.issues}
    assert {"drainage", "garbage", "streetlight"}.issubset(cats)
    assert out.reported_duration is not None
    assert out.analysis_source == "deterministic_rules"


def test_agent3_jurisdiction_postgis_and_ambiguity() -> None:
    issues = [ExtractedIssue(category="drainage", description="Blocked drain")]

    missing = run_jurisdiction_lookup(issues=issues, latitude=None, longitude=None)
    assert missing.location_ambiguous is True
    assert missing.needs_citizen_confirmation is True
    assert missing.lookup_method == "missing_coordinates"

    def fake_postgis(lat: float, lng: float):
        assert lat == 17.24 and lng == 78.59
        return [
            {
                "code": "SYN-RURAL-GP-01",
                "name_en": "Synthetic Demo GP 01",
                "classification": "rural",
                "is_synthetic": True,
            }
        ]

    resolved = run_jurisdiction_lookup(
        issues=issues,
        latitude=17.24,
        longitude=78.59,
        postgis_lookup=fake_postgis,
    )
    assert resolved.lookup_method == "postgis"
    assert resolved.area_classification == "rural"
    assert resolved.responsible_departments[0].department_code == 12
    assert resolved.needs_citizen_confirmation is True


def test_agent4_community_intelligence_never_auto_merges() -> None:
    samples = [
        ExistingComplaintSample(
            id="c-1",
            reference_code="PV-2026-0001",
            description="Village drainage blocked near school for three days",
            latitude=17.2405,
            longitude=78.5905,
            categories=["drainage"],
        ),
        ExistingComplaintSample(
            id="c-2",
            reference_code="PV-2026-0002",
            description="Blocked drainage and garbage pile near school",
            latitude=17.2408,
            longitude=78.5902,
            categories=["drainage", "garbage"],
        ),
    ]
    out = run_community_intelligence(
        description=_demo_transcript(),
        categories=["drainage", "garbage", "streetlight"],
        latitude=17.2406,
        longitude=78.5904,
        existing_complaints=samples,
    )
    assert len(out.duplicate_candidates) == 2
    assert out.cluster_detected is True
    assert out.auto_merged is False


def test_agent5_health_risk_never_diagnoses_or_declares_outbreak() -> None:
    issues = [
        ExtractedIssue(category="drainage", description="Blocked drain"),
        ExtractedIssue(category="stagnant_water", description="Stagnant water near school"),
    ]
    out = run_public_health_risk(issues=issues, transcript=_demo_transcript())
    assert out.triggered is True
    assert out.inspection_recommended is True
    assert out.is_medical_diagnosis is False
    assert out.declares_outbreak is False
    assert out.human_review_required is True
    assert out.signals[0].risk_level == "high"

    # Non-health complaint skips health agent
    skip = run_public_health_risk(
        issues=[ExtractedIssue(category="streetlight", description="Light off")],
        transcript="One streetlight bulb is off.",
    )
    assert skip.triggered is False


def test_agent6_action_planning_and_agent7_monitoring() -> None:
    issues = run_issue_understanding(_demo_transcript()).issues
    jur = run_jurisdiction_lookup(issues=issues, latitude=None, longitude=None, area_hint="rural")
    health = run_public_health_risk(issues=issues, transcript=_demo_transcript())
    plan = run_action_planning(jurisdiction=jur, health_risk=health)

    assert plan.requires_human_officer_approval is True
    assert all(a.status == "ai_recommendation" for a in plan.recommended_actions)
    assert all(a.officially_issued is False for a in plan.recommended_actions)
    assert all(a.approval_required is True for a in plan.recommended_actions)

    overdue = run_resolution_monitoring(days_open=10, sla_days=7, officer_confirmed=False)
    assert overdue.is_overdue is True
    assert overdue.escalation_recommended is True
    assert overdue.can_mark_resolved is False

    resolved = run_resolution_monitoring(
        days_open=3,
        sla_days=7,
        has_after_evidence=True,
        officer_confirmed=True,
    )
    assert resolved.can_mark_resolved is True


def test_agent8_and_full_langgraph_demo_interrupt_and_resume() -> None:
    jur = run_jurisdiction_lookup(
        issues=run_issue_understanding(_demo_transcript()).issues,
        latitude=17.24,
        longitude=78.59,
        postgis_lookup=lambda _lat, _lng: [
            {
                "code": "SYN-RURAL-GP-01",
                "name_en": "Synthetic Demo GP 01",
                "classification": "rural",
                "is_synthetic": True,
            }
        ],
    )
    dests = run_government_destination_selection(jurisdiction=jur, include_sandbox=True)
    codes = {d.provider_code for d in dests.destinations}
    assert "meekosam" in codes
    assert "sandbox" in codes
    assert dests.submitted is False

    graph = build_thor_graph(
        postgis_lookup=lambda _lat, _lng: [
            {
                "code": "SYN-RURAL-GP-01",
                "name_en": "Synthetic Demo GP 01",
                "classification": "rural",
                "is_synthetic": True,
            }
        ]
    )
    cfg = {"configurable": {"thread_id": "demo-thread-1"}}
    graph.invoke(
        {
            "thread_id": "demo-thread-1",
            "run_id": "demo-run-1",
            "transcript": _demo_transcript(),
            "latitude": 17.24,
            "longitude": 78.59,
            "request_sandbox_submission": True,
            "trace": [],
        },
        config=cfg,
    )
    paused = graph.get_state(cfg)
    assert paused.next == ("citizen_review_and_consent",)

    resumed = resume_thor_workflow(graph, "demo-thread-1", consent_given=True)
    assert resumed["authorization_passed"] is True
    assert resumed["submission_result"]["is_simulated"] is True
    assert resumed["submission_result"]["label"] == SANDBOX_LABEL
    assert resumed["submission_result"]["external_reference_id"].startswith("SIM-PV-")
    assert "health_risk_assessment" in resumed["trace"]
    assert "external_status_monitoring" in resumed["trace"]


def test_govconnect_consent_idempotency_assisted_and_webhooks() -> None:
    svc = GovConnectService()
    pkg = ComplaintPackage(
        complaint_id="cmp-1",
        reference_code="PV-2026-0001",
        categories=["drainage", "garbage"],
        department_code=10,
        description_en=_demo_transcript(),
        location_address="Main Road",
        area_classification="rural",
    )

    # Sandbox requires explicit citizen consent and enforces idempotency
    prepared = svc.prepare_submission(provider_code="sandbox", package=pkg, citizen_id=CITIZEN_A)
    with pytest.raises(ConsentRequiredError):
        asyncio.run(svc.execute_submission(prepared.submission_id, actor_citizen_id=CITIZEN_A))

    with pytest.raises(ConsentRequiredError):
        svc.record_consent(prepared.submission_id, actor_citizen_id=CITIZEN_B, consent_given=True)

    svc.record_consent(prepared.submission_id, actor_citizen_id=CITIZEN_A, consent_given=True)
    res1 = asyncio.run(svc.execute_submission(prepared.submission_id, actor_citizen_id=CITIZEN_A))
    res2 = asyncio.run(svc.execute_submission(prepared.submission_id, actor_citizen_id=CITIZEN_A))
    assert res1.is_simulated is True
    assert res1.external_reference_id == res2.external_reference_id  # Idempotent!

    # Sandbox webhook status synchronization
    event = svc.process_webhook_event(
        "sandbox",
        {
            "external_reference_id": res1.external_reference_id,
            "status": "INSPECTION_SCHEDULED_SIMULATED",
            "remarks": "Field check queued",
        },
        signature_verified=True,
    )
    assert event is not None and event.is_simulated is True

    # Assisted portal mode never claims automated submission
    assisted = svc.prepare_submission(provider_code="puramithra", package=pkg, citizen_id=CITIZEN_A)
    svc.record_consent(assisted.submission_id, actor_citizen_id=CITIZEN_A, consent_given=True)
    assisted_res = asyncio.run(
        svc.execute_submission(assisted.submission_id, actor_citizen_id=CITIZEN_A)
    )
    assert assisted_res.success is False
    assert assisted_res.submission_status == "awaiting_citizen_action"
    assert assisted_res.external_reference_id is None

    linked = svc.record_manual_reference(
        assisted.submission_id,
        actor_citizen_id=CITIZEN_A,
        external_reference_id="PUR-OFFICIAL-12345",
    )
    assert linked.verification_status == "citizen_provided"

    # Webhook signature verification
    body = b'{"status":"updated"}'
    sig = compute_webhook_signature("my-secret", body)
    assert verify_webhook_signature(secret="my-secret", raw_body=body, provided_signature=sig)
    assert not verify_webhook_signature(secret="my-secret", raw_body=body, provided_signature="bad")
    assert not verify_webhook_signature(secret=None, raw_body=body, provided_signature=sig)
    assert SandboxConnector().get_capabilities().readiness_status == "sandbox_only"


def test_govconnect_and_agent_api_endpoints() -> None:
    settings = Settings(
        _env_file=None,
        app_env="test",
        log_level="WARNING",
        supabase_url="https://example.supabase.co",
        supabase_publishable_key="sb_test",
        supabase_service_role_key="service-role-test",
    )

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/auth/v1/user":
            return httpx.Response(200, json={"id": CITIZEN_A})
        if request.url.path == "/rest/v1/profiles":
            return httpx.Response(
                200, json=[{"id": CITIZEN_A, "role": "citizen", "is_active": True}]
            )
        return httpx.Response(404)

    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_supabase_client] = lambda: SupabaseClient(
        settings, transport=httpx.MockTransport(handler)
    )

    with TestClient(app) as api:
        providers = api.get("/api/v1/govconnect/providers")
        assert providers.status_code == 200
        readiness = {p["provider_code"]: p["readiness_status"] for p in providers.json()}
        assert readiness["puramithra"] == "assisted_only"
        assert readiness["meekosam"] == "assisted_only"
        assert readiness["health_department"] == "not_configured"
        assert readiness["sandbox"] == "sandbox_only"
        assert "connected" not in readiness.values()

        # Unsigned webhook rejected
        wh = api.post(
            "/api/v1/govconnect/webhooks/sandbox",
            content=json.dumps({"status": "ok"}),
            headers={"Content-Type": "application/json"},
        )
        assert wh.status_code == 401

        # Authenticated agent analysis returns 3 extracted issues & approval_required=True
        res = api.post(
            "/api/v1/agents/analyze-complaint",
            headers={"Authorization": "Bearer valid-token"},
            json={"transcript": _demo_transcript(), "request_sandbox_submission": False},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["approval_required"] is True
        assert len(data["issue_extraction"]["issues"]) >= 3
        assert data["health_risk"]["is_medical_diagnosis"] is False
