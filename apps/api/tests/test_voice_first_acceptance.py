"""End-to-end acceptance test for the voice-first rural citizen journey (Telugu + Mock Gov)."""

from __future__ import annotations

import httpx
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.database import SupabaseClient, get_supabase_client
from app.govconnect.service import GovConnectService, get_govconnect_service
from app.govconnect.tracking.mock_status_engine import DEMO_RESPONSE_DISCLAIMER
from app.main import create_app

CITIZEN_ID = "11111111-1111-4111-8111-111111111111"
OFFICER_ID = "22222222-2222-4222-8222-222222222222"


def _make_test_app():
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

    fresh_gov = GovConnectService()
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_supabase_client] = lambda: SupabaseClient(
        settings, transport=httpx.MockTransport(handler)
    )
    app.dependency_overrides[get_govconnect_service] = lambda: fresh_gov
    return app


def test_complete_telugu_voice_first_journey() -> None:
    app = _make_test_app()
    citizen_headers = {"Authorization": "Bearer citizen-tok"}
    officer_headers = {"Authorization": "Bearer officer-tok"}

    with TestClient(app) as api:
        # Step 1: Citizen speaks a Telugu multi-issue complaint without location
        t1 = api.post(
            "/api/v1/voice/converse",
            headers=citizen_headers,
            json={
                "transcript": (
                    "మా ఊరిలో డ్రైనేజీ బ్లాక్ అయింది మరియు మూడు రోజులుగా చెత్త కూడా తీసుకెళ్లలేదు. వీధి దీపాలు వెలగడం లేదు."
                ),
                "language_code": "auto",
            },
        )
        assert t1.status_code == 200
        d1 = t1.json()
        assert d1["state"] == "needs_location"
        assert d1["spoken_language"] == "te-IN"
        cats = {i["category"] for i in d1["extracted_issues"]}
        assert {"drainage", "garbage", "streetlight"}.issubset(cats)
        session_id = d1["session_id"]

        # Step 2: Citizen gives village name by voice -> prepared + asks verbal YES/NO
        t2 = api.post(
            "/api/v1/voice/converse",
            headers=citizen_headers,
            json={
                "session_id": session_id,
                "transcript": "రామపురం గ్రామం",
            },
        )
        assert t2.status_code == 200
        d2 = t2.json()
        assert d2["state"] == "awaiting_consent"
        assert d2["requires_consent"] is True
        assert d2["provider_code"] == "mock_meekosam"
        assert "అవును" in d2["spoken_text"]
        sub_id = d2["submission_id"]

        # Step 3: Citizen says YES in Telugu ("అవును") -> auto mock submit!
        t3 = api.post(
            "/api/v1/voice/converse",
            headers=citizen_headers,
            json={
                "session_id": session_id,
                "transcript": "అవును",
            },
        )
        assert t3.status_code == 200
        d3 = t3.json()
        assert d3["state"] == "submitted_demo"
        assert d3["is_simulated"] is True
        assert d3["disclaimer"] == DEMO_RESPONSE_DISCLAIMER
        ref_id = d3["reference_id"]
        assert ref_id.startswith("DEMO-MEE-")
        assert ref_id in d3["spoken_text"]

        # Step 4: Officer advances simulated status to ACTION IN PROGRESS — DEMO
        adv = api.post(
            f"/api/v1/govconnect/demo/submissions/{sub_id}/advance-status",
            headers=officer_headers,
            json={"scenario_id": "scenario_c_in_progress"},
        )
        assert adv.status_code == 200

        # Step 5: Citizen asks for complaint status by voice in Telugu
        t4 = api.post(
            "/api/v1/voice/converse",
            headers=citizen_headers,
            json={
                "transcript": "నా ఫిర్యాదు స్థితి ఏమిటి?",
                "language_code": "te-IN",
            },
        )
        assert t4.status_code == 200
        d4 = t4.json()
        assert d4["state"] == "status_reported"
        assert d4["reference_id"] == ref_id
        assert d4["external_status"] == "ACTION IN PROGRESS — DEMO"
        assert ref_id in d4["spoken_text"]
        assert "ACTION IN PROGRESS" in d4["spoken_text"]


def test_internal_knowledge_voice_answer_and_verbal_cancel() -> None:
    app = _make_test_app()
    citizen_headers = {"Authorization": "Bearer citizen-tok"}

    with TestClient(app) as api:
        # Voice question answered silently from internal KB (no RAG jargon!)
        kb = api.post(
            "/api/v1/voice/converse",
            headers=citizen_headers,
            json={
                "transcript": "నిల్వ నీటి సమస్యకు ఏ శాఖ బాధ్యత?",
                "language_code": "te-IN",
            },
        )
        assert kb.status_code == 200
        kb_data = kb.json()
        assert kb_data["state"] == "knowledge_answered"
        assert "ప్రజారోగ్య" in kb_data["spoken_text"]
        assert "vector" not in kb_data["spoken_text"].lower()
        assert "rag" not in kb_data["spoken_text"].lower()

        # Verbal cancellation ("వద్దు") prevents mock submission
        rep = api.post(
            "/api/v1/voice/converse",
            headers=citizen_headers,
            json={
                "transcript": "Drainage is blocked near Main Road ward 2",
                "location_hint": "Main Road ward 2",
                "area_hint": "urban",
            },
        )
        assert rep.json()["state"] == "awaiting_consent"
        cancel = api.post(
            "/api/v1/voice/converse",
            headers=citizen_headers,
            json={
                "session_id": rep.json()["session_id"],
                "transcript": "వద్దు",
            },
        )
        assert cancel.status_code == 200
        assert cancel.json()["state"] == "cancelled"
        assert cancel.json()["reference_id"] is None
