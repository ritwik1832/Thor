"""Phase 13 — Adversarial Scenario Matrix (A–T) & 5x Clean E2E Demonstration Runs."""

from __future__ import annotations

import io
import time

import httpx
from fastapi.testclient import TestClient
from PIL import Image

from app.agents.community_intelligence import run_community_intelligence
from app.agents.issue_understanding import run_issue_understanding
from app.agents.jurisdiction_agent import run_jurisdiction_lookup
from app.agents.public_health_risk import run_public_health_risk
from app.agents.schemas import ExistingComplaintSample, ExtractedIssue
from app.community.geography.location_validator import validate_location
from app.core.config import Settings, get_settings
from app.core.database import SupabaseClient, get_supabase_client
from app.govconnect.schemas import ComplaintPackage
from app.govconnect.service import GovConnectService, get_govconnect_service
from app.knowledge.internal_kb import answer_internal_service_question
from app.main import create_app
from app.monitoring.lifecycle import InvalidLifecycleTransitionError, validate_transition
from app.monitoring.service import ResolutionMonitoringService, get_monitoring_service
from app.services.llm_service import GeminiLlmService
from app.vision.gemini_vision import VisionNotConfiguredError
from app.vision.service import VisionIntelligenceService

CITIZEN_A = "11111111-1111-4111-8111-111111111111"
CITIZEN_B = "44444444-4444-4444-8444-444444444444"
OFFICER_ID = "22222222-2222-4222-8222-222222222222"
ADMIN_ID = "33333333-3333-4333-8333-333333333333"


def _make_client(*, supabase_offline: bool = False) -> tuple[TestClient, GovConnectService]:
    settings = Settings(
        _env_file=None,
        app_env="test",
        log_level="WARNING",
        supabase_url="https://example.supabase.co",
        supabase_publishable_key="sb_test",
        supabase_service_role_key="service-role-test",
        gemini_api_key=None,
        sarvam_api_key=None,
        enable_fine_tuning=False,
        allow_paid_tuning_jobs=False,
    )
    users = {
        "citizen-a": (CITIZEN_A, "citizen"),
        "citizen-b": (CITIZEN_B, "citizen"),
        "officer": (OFFICER_ID, "officer"),
        "admin": (ADMIN_ID, "admin"),
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if supabase_offline:
            raise httpx.ConnectError("Simulated DB outage")
        tok = request.headers.get("Authorization", "").removeprefix("Bearer ")
        uid, role = users.get(tok, ("", ""))
        if not uid:
            return httpx.Response(401)
        if request.url.path == "/auth/v1/user":
            return httpx.Response(200, json={"id": uid})
        if request.url.path == "/rest/v1/profiles":
            return httpx.Response(200, json=[{"id": uid, "role": role, "is_active": True}])
        return httpx.Response(404)

    gov = GovConnectService()
    mon = ResolutionMonitoringService()
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_govconnect_service] = lambda: gov
    app.dependency_overrides[get_monitoring_service] = lambda: mon
    app.dependency_overrides[get_supabase_client] = lambda: SupabaseClient(
        settings, transport=httpx.MockTransport(handler)
    )
    return TestClient(app), gov


def test_adversarial_scenarios_a_through_p() -> None:
    # A. Three complaints in one conversation
    multi = run_issue_understanding("మా గ్రామంలో డ్రైనేజ్ బ్లాక్ అయింది, చెత్త తీసుకెళ్లలేదు, నిల్వ నీరు ఉంది.")
    assert {"drainage", "garbage", "stagnant_water"}.issubset({i.category for i in multi.issues})

    # B. Incomplete complaint description
    incomplete = run_issue_understanding("Please help, problem here.")
    assert incomplete.issues[0].category == "general_civic"

    # C. Ambiguous location -> requires citizen confirmation
    jur_missing = run_jurisdiction_lookup(issues=multi.issues, latitude=None, longitude=None)
    assert jur_missing.location_ambiguous is True
    assert jur_missing.needs_citizen_confirmation is True

    # D. Incorrect / out-of-bounds coordinates
    bad = validate_location(latitude=200.0, longitude=80.6, gps_permission_granted=True)
    assert bad.is_valid is False

    # E. No GPS permission downgrades GPS_VERIFIED
    no_gps = validate_location(
        latitude=16.5,
        longitude=80.6,
        location_precision="GPS_VERIFIED",
        gps_permission_granted=False,
    )
    assert no_gps.location_precision == "LOCALITY_APPROXIMATE"
    assert no_gps.usable_for_exact_jurisdiction is False

    # G. Duplicate complaint reports never auto-merge
    dup = run_community_intelligence(
        description="Drainage blocked near school",
        categories=["drainage"],
        latitude=16.5062,
        longitude=80.6480,
        existing_complaints=[
            ExistingComplaintSample(
                id="e1",
                reference_code="REF-1",
                description="Drainage blocked near school gate",
                latitude=16.5063,
                longitude=80.6481,
                categories=["drainage"],
            )
        ],
    )
    assert dup.auto_merged is False
    assert dup.duplicate_candidates

    # I. Unsupported government info question abstains safely
    _ans, _lang, dept, cat = answer_internal_service_question(
        "How do I apply for a foreign passport?", preferred_language="en-IN"
    )
    assert dept is None and cat is None

    # K. Gemini service failure falls back transparently without fabricating AI output
    broken_llm = GeminiLlmService(Settings(_env_file=None, app_env="test", gemini_api_key=None))
    fallback = run_issue_understanding("Drainage blocked", llm_service=broken_llm)
    assert fallback.analysis_source == "deterministic_rules"

    # H/L. Vision unconfigured returns VisionNotConfiguredError (never fakes analysis)
    img = Image.new("RGB", (100, 100), (10, 20, 30))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    vis = VisionIntelligenceService(Settings(_env_file=None, app_env="test", gemini_api_key=None))
    try:
        vis.analyze_complaint_photo(buf.getvalue(), owner_id=CITIZEN_A)
        raise AssertionError("Expected VisionNotConfiguredError")
    except VisionNotConfiguredError:
        pass

    # M. Database outage -> health reports unreachable (never fake healthy DB)
    offline_client, _ = _make_client(supabase_offline=True)
    h = offline_client.get("/api/v1/health")
    assert h.status_code == 200
    assert h.json()["integrations"]["database_status"] in ("unreachable", "error")

    # O. Duplicate GovConnect submission prevention (idempotency)
    client, gov = _make_client()
    pkg = ComplaintPackage(
        complaint_id="cmp-idem-1",
        reference_code="PV-IDEM-1",
        categories=["drainage"],
        department_code=10,
        description_en="Blocked drainage",
        location_address="Demo Sector Alpha",
        area_classification="urban",
    )
    prep = gov.prepare_submission(
        provider_code="mock_puramithra",
        package=pkg,
        citizen_id=CITIZEN_A,
    )
    gov.record_consent(prep.submission_id, actor_citizen_id=CITIZEN_A, consent_given=True)
    first = client.post(
        f"/api/v1/govconnect/submissions/{prep.submission_id}/execute",
        headers={"Authorization": "Bearer citizen-a"},
    ).json()
    second = client.post(
        f"/api/v1/govconnect/submissions/{prep.submission_id}/execute",
        headers={"Authorization": "Bearer citizen-a"},
    ).json()
    assert first["external_reference_id"] == second["external_reference_id"]
    assert first["is_simulated"] is True

    # P. Citizen disputes resolution -> valid reopen transition only
    try:
        validate_transition(
            from_status="resolved", to_status="submitted", has_evidence=True, officer_confirmed=True
        )
        raise AssertionError("Expected InvalidLifecycleTransitionError")
    except InvalidLifecycleTransitionError:
        pass
    validate_transition(
        from_status="resolved", to_status="reopened", has_evidence=True, officer_confirmed=False
    )

    # Verify Public Health Risk never diagnoses or declares outbreak
    hr = run_public_health_risk(
        issues=[
            ExtractedIssue(category="stagnant_water", description="Stagnant water near school")
        ],
        transcript="Stagnant water near school with mosquitoes",
    )
    assert hr.is_medical_diagnosis is False
    assert hr.declares_outbreak is False
    assert hr.human_review_required is True


def test_adversarial_security_q_through_t() -> None:
    client, gov = _make_client()

    # Q. Unauthorized officer action (citizen tries officer monitoring endpoint)
    assert (
        client.get(
            "/api/v1/monitoring/cases?dataset=demo", headers={"Authorization": "Bearer citizen-a"}
        ).status_code
        == 403
    )

    # R. Unauthorized admin action (officer tries admin model-lab & demo-control reset)
    assert (
        client.post(
            "/api/v1/demo-control/reset", headers={"Authorization": "Bearer officer"}
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/api/v1/model-lab/models", headers={"Authorization": "Bearer officer"}
        ).status_code
        == 403
    )

    # S. Citizen B cannot record consent or execute Citizen A's submission
    pkg = ComplaintPackage(
        complaint_id="cmp-priv-1",
        reference_code="PV-PRIV-1",
        categories=["garbage"],
        department_code=10,
        description_en="Garbage issue",
        location_address="Demo Colony Beta",
        area_classification="urban",
    )
    prep = gov.prepare_submission(
        provider_code="mock_puramithra",
        package=pkg,
        citizen_id=CITIZEN_A,
    )
    assert (
        client.post(
            f"/api/v1/govconnect/submissions/{prep.submission_id}/consent",
            json={"consent_given": True},
            headers={"Authorization": "Bearer citizen-b"},
        ).status_code
        == 403
    )

    # T. Attempted execution of unapproved external action (without consent) blocked
    assert (
        client.post(
            f"/api/v1/govconnect/submissions/{prep.submission_id}/execute",
            headers={"Authorization": "Bearer citizen-a"},
        ).status_code
        == 403
    )


def test_five_clean_consecutive_e2e_demo_runs() -> None:
    seen_refs: set[str] = set()
    timings_ms: list[float] = []

    for run_idx in range(5):
        client, _ = _make_client()
        hdr = {"Authorization": "Bearer citizen-a"}
        start = time.perf_counter()

        r1 = client.post(
            "/api/v1/voice/converse",
            json={
                "transcript": ("మా గ్రామంలో డ్రైనేజ్ బ్లాక్ అయింది, చెత్త పేరుకుపోయింది మరియు నిల్వ నీరు ఉంది."),
                "language_code": "te-IN",
            },
            headers=hdr,
        ).json()
        assert r1["state"] == "needs_location"
        sid = r1["session_id"]

        r2 = client.post(
            "/api/v1/voice/converse",
            json={
                "transcript": f"రామపురం గ్రామం వార్డు {run_idx + 1}",
                "language_code": "te-IN",
                "session_id": sid,
            },
            headers=hdr,
        ).json()
        assert r2["state"] == "awaiting_consent"

        r3 = client.post(
            "/api/v1/voice/converse",
            json={"transcript": "అవును", "language_code": "te-IN", "session_id": sid},
            headers=hdr,
        ).json()
        assert r3["state"] == "submitted_demo"
        assert r3["is_simulated"] is True
        ref = r3["reference_id"]
        assert ref.startswith("DEMO-") and ref not in seen_refs
        seen_refs.add(ref)

        r4 = client.post(
            "/api/v1/voice/converse",
            json={
                "transcript": f"నా ఫిర్యాదు {ref} స్థితి ఏమిటి?",
                "language_code": "te-IN",
                "session_id": sid,
            },
            headers=hdr,
        ).json()
        assert r4["state"] == "status_reported"
        assert ref in r4["spoken_text"]

        timings_ms.append((time.perf_counter() - start) * 1000)

    assert len(seen_refs) == 5
    assert max(timings_ms) < 5000.0
