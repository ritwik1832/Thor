"""Shared pytest fixtures for API tests."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import create_app


@pytest.fixture
def test_settings() -> Settings:
    """Provide isolated test settings without reading developer .env secrets."""
    return Settings(
        _env_file=None,
        app_name="PRAJAVOICE 360 API",
        app_env="test",
        app_version="0.2.0",
        log_level="WARNING",
        CORS_ORIGINS="http://localhost:3000",
        gemini_api_key=None,
        sarvam_api_key=None,
        supabase_url=None,
        supabase_publishable_key=None,
        supabase_service_role_key=None,
        supabase_db_url=None,
    )


@pytest.fixture
def client(test_settings: Settings) -> TestClient:
    """Return a FastAPI TestClient wired to isolated test settings."""
    app = create_app(test_settings)
    app.dependency_overrides[get_settings] = lambda: test_settings
    with TestClient(app) as test_client:
        yield test_client
