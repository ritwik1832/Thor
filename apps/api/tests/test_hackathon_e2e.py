"""Connected Phase 12 end-to-end hackathon test (Citizen -> Officer -> Resolution -> Reset)."""

from __future__ import annotations

import io

import httpx
from fastapi.testclient import TestClient
from PIL import Image

from app.agents.issue_understanding import run_issue_understanding
from app.community.service import CommunityIntelligenceService, get_community_service
from app.core.config import Settings, get_settings
from app.core.database import SupabaseClient, get_supabase_client
from app.govconnect.service import GovConnectService, get_govconnect_service
from app.main import create_app
from app.model_lab.service import ModelLabService, get_model_lab_service
from app.monitoring.service import ResolutionMonitoringService, get_monitoring_service
from app.vision.image_preprocessing import sanitize_and_preprocess_image

CITIZEN_ID = "11111111-1111-4111-8111-111111111111"
OFFICER_ID = "22222222-2222-4222-8222-222222222222"
ADMIN_ID = "33333333-3333-4333-8333-333333333333"


def _make_app_client() -> TestClient:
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

    fresh_gov = GovConnectService()
    fresh_comm = CommunityIntelligenceService()
    fresh_mon = ResolutionMonitoringService()
    fresh_lab = ModelLabService(settings)

    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_govconnect_service] = lambda: fresh_gov
    app.dependency_overrides[get_community_service] = lambda: fresh_comm
    app.dependency_overrides[get_monitoring_service] = lambda: fresh_mon
    app.dependency_overrides[get_model_lab_service] = lambda: fresh_lab
    app.dependency_overrides[get_supabase_client] = lambda: SupabaseClient(
        settings, transport=httpx.MockTransport(handler)
    )
    return TestClient(app)


def test_security_headers_and_telugu_rule_fix() -> None:
    client = _make_app_client()
    res = client.get("/health")
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert "strict-origin-when-cross-origin" in res.headers.get("Referrer-Policy", "")

    te = run_issue_understanding("మా వీధిలో డ్రైనేజ్ బ్లాక్ అయింది మరియు నీరు నిలిచిపోయింది.")
    assert {"drainage", "stagnant_water"}.issubset({i.category for i in te.issues})

    mixed = run_issue_understanding(
        "Main road lo streetlight panicheyadam ledu and drainage blocked."
    )
    cats = {i.category for i in mixed.issues}
    assert "drainage" in cats and "streetlight" in cats
    assert "road_damage" not in cats


def test_connected_hackathon_journey_and_admin_demo_reset() -> None:
    client = _make_app_client()
    c_hdr = {"Authorization": "Bearer citizen-tok"}
    o_hdr = {"Authorization": "Bearer officer-tok"}
    a_hdr = {"Authorization": "Bearer admin-tok"}

    # 1. Citizen Telugu voice complaint -> location -> YES consent -> DEMO ref
    r1 = client.post(
        "/api/v1/voice/converse",
        json={
            "transcript": (
                "మా గ్రామంలో డ్రైనేజ్ బ్లాక్ అయింది, మూడు రోజులుగా చెత్త తీసుకెళ్లలేదు, పాఠశాల దగ్గర వీధి దీపాలు వెలగడం లేదు."
            ),
            "language_code": "te-IN",
        },
        headers=c_hdr,
    ).json()
    assert r1["state"] == "needs_location"
    sid = r1["session_id"]

    r2 = client.post(
        "/api/v1/voice/converse",
        json={"transcript": "రామపురం గ్రామం", "language_code": "te-IN", "session_id": sid},
        headers=c_hdr,
    ).json()
    assert r2["state"] == "awaiting_consent"

    # Optional image strip test (never required)
    img = Image.new("RGB", (120, 120), (30, 80, 120))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    _, meta = sanitize_and_preprocess_image(buf.getvalue(), owner_id=CITIZEN_ID)
    assert meta.exif_stripped is True

    r3 = client.post(
        "/api/v1/voice/converse",
        json={"transcript": "అవును", "language_code": "te-IN", "session_id": sid},
        headers=c_hdr,
    ).json()
    assert r3["state"] == "submitted_demo"
    assert r3["reference_id"].startswith("DEMO-")

    # 2. Officer monitors, escalates, and views privacy-aggregated community overview
    assert client.get("/api/v1/community/overview?dataset=demo", headers=o_hdr).status_code == 200
    assert client.get("/api/v1/monitoring/cases?dataset=demo", headers=o_hdr).status_code == 200
    tr = client.post(
        "/api/v1/monitoring/cases/mon-demo-001/transition?dataset=demo",
        json={"to_status": "escalated", "notes": "Delayed SLA check"},
        headers=o_hdr,
    )
    assert tr.status_code == 200
    assert tr.json()["audit_event"]["to_status"] == "escalated"

    # 3. Citizen cannot call admin demo-control reset (403); admin can (200)
    assert client.post("/api/v1/demo-control/reset", headers=c_hdr).status_code == 403
    assert client.post("/api/v1/demo-control/reset", headers=o_hdr).status_code == 403
    assert client.get("/api/v1/demo-control/status", headers=a_hdr).status_code == 200
    assert client.post("/api/v1/demo-control/reset", headers=a_hdr).status_code == 200
    exp = client.get("/api/v1/demo-control/export-report", headers=a_hdr)
    assert exp.status_code == 200
    assert exp.json()["is_simulated"] is True
