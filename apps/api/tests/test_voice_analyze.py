"""Unit tests for POST /api/v1/voice/analyze (mandatory pre-submission confirmation draft)."""

from __future__ import annotations

import httpx
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.database import SupabaseClient, get_supabase_client
from app.main import create_app

CITIZEN_ID = "11111111-1111-4111-8111-111111111111"


def _settings() -> Settings:
    return Settings(
        _env_file=None,
        app_env="test",
        log_level="WARNING",
        supabase_url="https://example.supabase.co",
        supabase_publishable_key="sb_publishable_test",
        supabase_service_role_key="service-role-test",
    )


def _supabase_mock(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/auth/v1/user":
        if "good-token" in request.headers.get("Authorization", ""):
            return httpx.Response(200, json={"id": CITIZEN_ID, "email": "citizen@test.local"})
        return httpx.Response(401, json={"error": "invalid"})
    if request.url.path == "/rest/v1/profiles":
        return httpx.Response(200, json=[{"id": CITIZEN_ID, "role": "citizen", "is_active": True}])
    return httpx.Response(404)


def test_voice_analyze_extracts_draft_without_auto_submitting() -> None:
    cfg = _settings()
    app = create_app(cfg)
    app.dependency_overrides[get_settings] = lambda: cfg
    app.dependency_overrides[get_supabase_client] = lambda: SupabaseClient(
        cfg, transport=httpx.MockTransport(_supabase_mock)
    )

    with TestClient(app) as api:
        # Anonymous users rejected honestly
        unauth = api.post(
            "/api/v1/voice/analyze",
            json={"transcript": "Drainage is blocked near our village school."},
        )
        assert unauth.status_code == 401

        # Authenticated citizen receives structured confirmation draft (never auto-submitted!)
        res = api.post(
            "/api/v1/voice/analyze",
            headers={"Authorization": "Bearer good-token"},
            json={
                "transcript": (
                    "There is a drainage blockage near our village school. "
                    "Dirty water is collecting."
                ),
                "language_code": "en-IN",
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["needs_citizen_confirmation"] is True
        assert "drainage" in body["categories"]
        assert body["area_classification"] == "rural"
        assert body["department_code"] == 12
        assert body["mapping_status"] == "provisional"
        assert body["division_note"]
