"""Tests for Phase 9 Resolution Monitoring & Intelligent Escalation."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import httpx
import pytest
from fastapi.testclient import TestClient

from app.agents.resolution_monitoring import run_resolution_monitoring
from app.core.config import Settings, get_settings
from app.core.database import SupabaseClient, get_supabase_client
from app.main import create_app
from app.monitoring.detector import assess_complaint_monitoring
from app.monitoring.escalation import build_escalation_recommendation
from app.monitoring.lifecycle import InvalidLifecycleTransitionError, validate_transition
from app.monitoring.schemas import MonitoredComplaint
from app.monitoring.service import ResolutionMonitoringService, get_monitoring_service

CITIZEN_ID = "11111111-1111-4111-8111-111111111111"
OFFICER_ID = "22222222-2222-4222-8222-222222222222"


def _make_client() -> TestClient:
    settings = Settings(
        _env_file=None,
        app_env="test",
        log_level="WARNING",
        supabase_url="https://example.supabase.co",
        supabase_publishable_key="sb_test",
        supabase_service_role_key="service-role-test",
    )
    users = {
        "citizen-tok": (CITIZEN_ID, "citizen"),
        "officer-tok": (OFFICER_ID, "officer"),
    }

    def handler(request: httpx.Request) -> httpx.Response:
        tok = request.headers.get("Authorization", "").removeprefix("Bearer ")
        uid, role = users.get(tok, ("", ""))
        if not uid:
            return httpx.Response(401)
        if request.url.path == "/auth/v1/user":
            return httpx.Response(200, json={"id": uid})
        if request.url.path == "/rest/v1/profiles":
            return httpx.Response(200, json=[{"id": uid, "role": role, "is_active": True}])
        return httpx.Response(404)

    fresh = ResolutionMonitoringService()
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_monitoring_service] = lambda: fresh
    app.dependency_overrides[get_supabase_client] = lambda: SupabaseClient(
        settings, transport=httpx.MockTransport(handler)
    )
    return TestClient(app)


def test_lifecycle_guards_block_invalid_and_unconfirmed_closures() -> None:
    with pytest.raises(InvalidLifecycleTransitionError):
        validate_transition(
            from_status="submitted",
            to_status="closed",
            has_evidence=True,
            officer_confirmed=True,
        )

    with pytest.raises(InvalidLifecycleTransitionError, match="officer confirmation"):
        validate_transition(
            from_status="in_progress",
            to_status="resolved",
            has_evidence=True,
            officer_confirmed=False,
        )

    with pytest.raises(InvalidLifecycleTransitionError, match="evidence"):
        validate_transition(
            from_status="in_progress",
            to_status="resolved",
            has_evidence=False,
            officer_confirmed=True,
        )

    validate_transition(
        from_status="in_progress",
        to_status="resolved",
        has_evidence=True,
        officer_confirmed=True,
    )


def test_detector_flags_all_8_monitoring_signals_and_requires_approval() -> None:
    now = datetime(2026, 12, 29, 12, 0, tzinfo=UTC)
    case_a = MonitoredComplaint(
        case_id="c1",
        reference_code="REF-1",
        category="drainage",
        department_code=10,
        department_name="MAUD",
        locality_label="Demo Alpha",
        priority="high",
        status="in_progress",
        created_at=now - timedelta(days=10),
        last_department_update_at=now - timedelta(days=5),
        work_order_due_at=now - timedelta(days=1),
        reopen_count=2,
        citizen_rating=1,
        part_of_recurring_cluster=True,
        is_simulated=True,
    )
    a = assess_complaint_monitoring(case_a, now=now)
    assert {
        "delayed",
        "missing_department_update",
        "overdue_work_order",
        "repeatedly_reopened",
        "citizen_dissatisfaction",
        "recurring_community_issue",
    }.issubset(set(a.signals))
    assert a.recommended_tier == "level_3_department_head_review"
    assert a.can_mark_resolved is False

    rec = build_escalation_recommendation(a, now=now)
    assert rec is not None
    assert rec.approval_required is True
    assert rec.auto_dispatched is False

    case_b = MonitoredComplaint(
        case_id="c2",
        reference_code="REF-2",
        category="garbage",
        department_code=10,
        department_name="MAUD",
        locality_label="Demo Beta",
        status="awaiting_approval",
        created_at=now - timedelta(days=3),
        approval_requested_at=now - timedelta(days=3),
        has_before_evidence=False,
        has_after_evidence=False,
    )
    b = assess_complaint_monitoring(case_b, now=now)
    assert "pending_approval" in b.signals
    assert "incomplete_evidence" in b.signals


def test_monitoring_api_rbac_audit_and_demo_live_separation() -> None:
    client = _make_client()
    assert client.get("/api/v1/monitoring/overview").status_code == 401
    assert (
        client.get(
            "/api/v1/monitoring/overview", headers={"Authorization": "Bearer citizen-tok"}
        ).status_code
        == 403
    )

    ov_demo = client.get(
        "/api/v1/monitoring/overview?dataset=demo",
        headers={"Authorization": "Bearer officer-tok"},
    )
    assert ov_demo.status_code == 200
    assert ov_demo.json()["total_monitored_cases"] == 4
    assert ov_demo.json()["is_simulated"] is True

    ov_live = client.get(
        "/api/v1/monitoring/overview?dataset=live",
        headers={"Authorization": "Bearer officer-tok"},
    )
    assert ov_live.status_code == 200
    assert ov_live.json()["total_monitored_cases"] == 0

    # Transition without evidence blocked (422)
    blocked = client.post(
        "/api/v1/monitoring/cases/mon-demo-001/transition?dataset=demo",
        json={"to_status": "resolved", "officer_confirmed": True},
        headers={"Authorization": "Bearer officer-tok"},
    )
    assert blocked.status_code == 422

    # Escalation transition allowed & audited
    ok = client.post(
        "/api/v1/monitoring/cases/mon-demo-001/transition?dataset=demo",
        json={"to_status": "escalated", "notes": "Delayed SLA review"},
        headers={"Authorization": "Bearer officer-tok"},
    )
    assert ok.status_code == 200
    assert ok.json()["audit_event"]["from_status"] == "in_progress"
    assert ok.json()["audit_event"]["to_status"] == "escalated"

    # Officer review escalation
    escs = client.get(
        "/api/v1/monitoring/escalations?dataset=demo",
        headers={"Authorization": "Bearer officer-tok"},
    ).json()
    assert len(escs) >= 1
    assert escs[0]["auto_dispatched"] is False
    rev = client.post(
        f"/api/v1/monitoring/escalations/{escs[0]['recommendation_id']}/review?dataset=demo",
        json={"decision": "approved", "notes": "Queued for supervisor check"},
        headers={"Authorization": "Bearer officer-tok"},
    )
    assert rev.status_code == 200
    assert rev.json()["review_status"] == "approved"


def test_agent7_delegation_backward_compatible() -> None:
    res = run_resolution_monitoring(days_open=10, sla_days=7, officer_confirmed=False)
    assert res.is_overdue is True
    assert res.escalation_recommended is True
    assert res.can_mark_resolved is False
