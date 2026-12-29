"""Tests for the 4 local GOVCONNECT 360 mock government providers and status engine."""

from __future__ import annotations

import asyncio
import re

import httpx
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.database import SupabaseClient, get_supabase_client
from app.govconnect.schemas import ComplaintPackage
from app.govconnect.service import GovConnectService, get_govconnect_service
from app.govconnect.tracking.mock_status_engine import DEMO_RESPONSE_DISCLAIMER
from app.main import create_app

CITIZEN_ID = "11111111-1111-4111-8111-111111111111"
OFFICER_ID = "22222222-2222-4222-8222-222222222222"
ADMIN_ID = "33333333-3333-4333-8333-333333333333"


def _pkg(categories: list[str], dept_code: int = 10) -> ComplaintPackage:
    return ComplaintPackage(
        complaint_id="cmp-mock-1",
        reference_code="PV-2026-MOCK01",
        categories=categories,
        department_code=dept_code,
        description_en="Demo municipal drainage blockage.",
        description_te="డెమో డ్రైనేజీ బ్లాక్ అయింది.",
        location_address="Demo Ward 01",
        area_classification="urban",
    )


def test_all_four_mock_providers_generate_unique_demo_refs() -> None:
    svc = GovConnectService()
    cases = [
        ("mock_puramithra", ["drainage"], 10, r"^DEMO-PUR-\d{4}-000001$"),
        ("mock_meekosam", ["road_damage"], 12, r"^DEMO-MEE-\d{4}-000001$"),
        ("mock_cpgrams", ["sanitation"], 10, r"^DEMO-CPG-\d{4}-000001$"),
        ("mock_health", ["stagnant_water"], 25, r"^DEMO-HLT-\d{4}-000001$"),
    ]
    for provider, cats, dept, pattern in cases:
        prepared = svc.prepare_submission(
            provider_code=provider,
            package=_pkg(cats, dept),
            citizen_id=CITIZEN_ID,
        )
        assert prepared.is_simulated is True
        svc.record_consent(prepared.submission_id, actor_citizen_id=CITIZEN_ID, consent_given=True)
        res = asyncio.run(
            svc.execute_submission(prepared.submission_id, actor_citizen_id=CITIZEN_ID)
        )
        assert res.success is True
        assert res.is_simulated is True
        assert res.verification_status == "simulated_demo"
        assert DEMO_RESPONSE_DISCLAIMER in res.message
        assert res.external_reference_id is not None
        assert re.match(pattern, res.external_reference_id)


def test_mock_provider_category_validation_and_progression() -> None:
    svc = GovConnectService()
    # Health mock rejects unrelated streetlight category
    try:
        svc.prepare_submission(
            provider_code="mock_health",
            package=_pkg(["streetlight"], 10),
            citizen_id=CITIZEN_ID,
        )
        raise AssertionError("Expected ValueError for unsupported category")
    except ValueError:
        pass

    prepared = svc.prepare_submission(
        provider_code="mock_puramithra",
        package=_pkg(["drainage"], 10),
        citizen_id=CITIZEN_ID,
    )
    svc.record_consent(prepared.submission_id, actor_citizen_id=CITIZEN_ID, consent_given=True)
    asyncio.run(svc.execute_submission(prepared.submission_id, actor_citizen_id=CITIZEN_ID))

    step1 = svc.advance_demo_status(prepared.submission_id, scenario_id="scenario_a_ack")
    assert step1["status"] == "ACKNOWLEDGED — DEMO"
    assert step1["is_simulated"] is True
    assert step1["disclaimer"] == DEMO_RESPONSE_DISCLAIMER
    assert len(step1["message_te"]) > 0

    step2 = svc.advance_demo_status(prepared.submission_id, scenario_id="scenario_d_resolved")
    assert step2["status"] == "CLOSED — DEMO"

    reset_info = svc.reset_demo_state()
    assert reset_info["removed_simulated_submissions"] == 1


def test_demo_admin_endpoints_enforce_strict_rbac() -> None:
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
        "admin-tok": (ADMIN_ID, "admin"),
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

    fresh_svc = GovConnectService()
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_supabase_client] = lambda: SupabaseClient(
        settings, transport=httpx.MockTransport(handler)
    )
    app.dependency_overrides[get_govconnect_service] = lambda: fresh_svc

    with TestClient(app) as api:
        # Provider lookup & scenarios endpoints
        p = api.get("/api/v1/govconnect/providers/mock_puramithra")
        assert p.status_code == 200
        assert p.json()["readiness_status"] == "sandbox_only"

        assert api.get("/api/v1/govconnect/providers/does_not_exist").status_code == 404
        assert len(api.get("/api/v1/govconnect/demo/scenarios").json()) == 4

        # Citizen prepares, consents & executes mock submission
        sub = api.post(
            "/api/v1/govconnect/prepare-submission",
            headers={"Authorization": "Bearer citizen-tok"},
            json={
                "provider_code": "mock_puramithra",
                "complaint_package": _pkg(["drainage"]).model_dump(),
            },
        )
        assert sub.status_code == 201
        sub_id = sub.json()["submission_id"]

        api.post(
            f"/api/v1/govconnect/submissions/{sub_id}/consent",
            headers={"Authorization": "Bearer citizen-tok"},
            json={"consent_given": True},
        )
        exec_res = api.post(
            f"/api/v1/govconnect/submissions/{sub_id}/execute",
            headers={"Authorization": "Bearer citizen-tok"},
        )
        assert exec_res.status_code == 200
        assert exec_res.json()["external_reference_id"].startswith("DEMO-PUR-")

        # Citizen CANNOT advance demo status (403)
        assert (
            api.post(
                f"/api/v1/govconnect/demo/submissions/{sub_id}/advance-status",
                headers={"Authorization": "Bearer citizen-tok"},
                json={"scenario_id": "scenario_a_ack"},
            ).status_code
            == 403
        )

        # Officer CAN advance demo status (200)
        adv = api.post(
            f"/api/v1/govconnect/demo/submissions/{sub_id}/advance-status",
            headers={"Authorization": "Bearer officer-tok"},
            json={"scenario_id": "scenario_b_review"},
        )
        assert adv.status_code == 200
        assert adv.json()["status"] == "UNDER REVIEW — DEMO"

        # Officer & Citizen CANNOT reset demo state (403)
        assert (
            api.post(
                "/api/v1/govconnect/demo/reset",
                headers={"Authorization": "Bearer citizen-tok"},
            ).status_code
            == 403
        )
        assert (
            api.post(
                "/api/v1/govconnect/demo/reset",
                headers={"Authorization": "Bearer officer-tok"},
            ).status_code
            == 403
        )

        # Admin CAN reset demo state (200)
        reset = api.post(
            "/api/v1/govconnect/demo/reset",
            headers={"Authorization": "Bearer admin-tok"},
        )
        assert reset.status_code == 200
        assert reset.json()["removed_simulated_submissions"] == 1
