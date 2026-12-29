"""Unit and integration tests for health-check endpoints and configuration safety."""

from fastapi.testclient import TestClient

from app.core.config import Settings


def test_root_health_returns_ok(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert "X-Request-ID" in response.headers

    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "PRAJAVOICE 360 API"
    assert data["version"] == "0.2.0"
    assert data["environment"] == "test"
    assert data["phase"] == "phase-2-database-foundation"
    assert data["human_approval_required"] is True
    assert data["integrations"] == {
        "gemini": "not_configured",
        "sarvam_voice": "not_configured",
        "supabase": "not_configured",
        "database_status": "not_configured",
        "government_portals": "not_integrated",
    }


def test_api_v1_health_returns_ok(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["integrations"]["database_status"] == "not_configured"
    assert data["integrations"]["government_portals"] == "not_integrated"


def test_request_id_is_echoed_when_provided(client: TestClient) -> None:
    response = client.get("/api/v1/health", headers={"X-Request-ID": "trace-123"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "trace-123"


def test_settings_mask_secrets_and_parse_cors() -> None:
    settings = Settings(
        _env_file=None,
        CORS_ORIGINS="http://localhost:3000, https://example.org ",
        gemini_api_key="test-secret-value",
        supabase_service_role_key="test-service-role-secret",
        sarvam_api_key="   ",
    )
    assert settings.cors_origins == ["http://localhost:3000", "https://example.org"]
    assert settings.gemini_configured is True
    assert settings.sarvam_configured is False
    assert settings.supabase_configured is False
    assert "test-secret-value" not in repr(settings)
    assert "test-service-role-secret" not in repr(settings)
