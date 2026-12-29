"""Tests for Supabase-backed FastAPI endpoints, auth verification, and evidence security."""

from __future__ import annotations

import json
from collections.abc import Iterator
from uuid import UUID

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.database import SupabaseClient, get_supabase_client
from app.main import create_app

CITIZEN_A_ID = "11111111-1111-4111-8111-111111111111"
CITIZEN_B_ID = "22222222-2222-4222-8222-222222222222"
DEPT_10_ID = "10101010-1010-4010-8010-101010101010"
COMPLAINT_ID = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"


def _configured_settings() -> Settings:
    return Settings(
        _env_file=None,
        app_name="PRAJAVOICE 360 API",
        app_env="test",
        app_version="0.2.0",
        log_level="WARNING",
        supabase_url="https://example-project.supabase.co",
        supabase_publishable_key="sb_publishable_test_key",
        supabase_service_role_key="test-service-role-secret",
    )


def _make_mock_client(handler) -> TestClient:
    settings = _configured_settings()
    app = create_app(settings)
    transport = httpx.MockTransport(handler)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_supabase_client] = lambda: SupabaseClient(
        settings,
        transport=transport,
    )
    return TestClient(app)


def test_unconfigured_supabase_returns_503_honestly(client: TestClient) -> None:
    response = client.get("/api/v1/departments")
    assert response.status_code == 503
    assert "not configured" in response.json()["detail"].lower()


def test_missing_bearer_token_returns_401() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError(f"Unexpected upstream call: {request.url}")

    with _make_mock_client(handler) as api:
        assert api.get("/api/v1/profiles/me").status_code == 401
        assert api.get("/api/v1/complaints").status_code == 401


def test_departments_and_services_listing() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/rest/v1/departments":
            return httpx.Response(
                200,
                json=[
                    {
                        "id": DEPT_10_ID,
                        "code": 10,
                        "slug": "maud",
                        "name_en": "Municipal Administration & Urban Development",
                        "name_te": "పురపాలక పరిపాలన",
                        "is_provisional": False,
                        "is_active": True,
                    }
                ],
            )
        if request.url.path == "/rest/v1/service_catalog":
            return httpx.Response(
                200,
                json=[
                    {
                        "id": "30303030-3030-4030-8030-303030303030",
                        "code": "SVC-DRAINAGE",
                        "slug": "drainage",
                        "name_en": "Drainage",
                        "name_te": "డ్రైనేజీ",
                        "default_department_id": DEPT_10_ID,
                        "domain_type": "cross_cutting",
                        "default_priority": "high",
                        "mapping_status": "provisional",
                        "is_active": True,
                    }
                ],
            )
        return httpx.Response(404)

    with _make_mock_client(handler) as api:
        depts = api.get("/api/v1/departments")
        assert depts.status_code == 200
        assert depts.json()[0]["code"] == 10

        services = api.get("/api/v1/departments/services")
        assert services.status_code == 200
        assert services.json()[0]["mapping_status"] == "provisional"


def test_auth_ignores_user_metadata_role_and_blocks_role_elevation() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/auth/v1/user":
            # Spoofed user_metadata tries to claim admin — must be ignored!
            return httpx.Response(
                200,
                json={
                    "id": CITIZEN_A_ID,
                    "email": "citizena@example.test",
                    "user_metadata": {"role": "admin"},
                },
            )
        if request.url.path == "/rest/v1/profiles":
            assert request.headers["Authorization"] == "Bearer citizen-jwt"
            return httpx.Response(
                200,
                json=[
                    {
                        "id": CITIZEN_A_ID,
                        "full_name": "Citizen A",
                        "phone": None,
                        "preferred_language": "te",
                        "role": "citizen",
                        "is_active": True,
                    }
                ],
            )
        return httpx.Response(404)

    with _make_mock_client(handler) as api:
        headers = {"Authorization": "Bearer citizen-jwt"}
        me = api.get("/api/v1/profiles/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["role"] == "citizen"

        # Attempting to inject role elevation fails Pydantic validation (extra="forbid")
        bad_patch = api.patch(
            "/api/v1/profiles/me",
            headers=headers,
            json={"full_name": "Citizen A", "role": "admin"},
        )
        assert bad_patch.status_code == 422


def test_complaint_creation_multi_issue_and_validation() -> None:
    captured_auth_headers: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/auth/v1/user":
            return httpx.Response(200, json={"id": CITIZEN_A_ID, "email": "a@test.local"})
        if request.url.path == "/rest/v1/profiles":
            return httpx.Response(
                200,
                json=[{"id": CITIZEN_A_ID, "role": "citizen", "is_active": True}],
            )
        if request.url.path == "/rest/v1/complaints" and request.method == "POST":
            captured_auth_headers.append(request.headers["Authorization"])
            body = json.loads(request.content.decode())
            assert body["citizen_id"] == CITIZEN_A_ID
            assert body["status"] == "submitted"
            return httpx.Response(
                201,
                json=[
                    {
                        "id": COMPLAINT_ID,
                        "reference_code": "PV-2026-AABBCCDD",
                        "citizen_id": CITIZEN_A_ID,
                        "title_en": body.get("title_en"),
                        "description_en": body.get("description_en"),
                        "description_te": body.get("description_te"),
                        "original_language": body["original_language"],
                        "structured_categories": [],
                        "latitude": body["latitude"],
                        "longitude": body["longitude"],
                        "area_classification": "urban",
                        "primary_department_id": None,
                        "source_channel": "web",
                        "priority": "medium",
                        "status": "submitted",
                    }
                ],
            )
        if request.url.path == "/rest/v1/complaint_issues" and request.method == "POST":
            issues = json.loads(request.content.decode())
            assert len(issues) == 2
            return httpx.Response(
                201,
                json=[
                    {
                        "id": f"40404040-4040-4040-8040-40404040400{i['issue_number']}",
                        "complaint_id": COMPLAINT_ID,
                        "issue_number": i["issue_number"],
                        "category_label": i["category_label"],
                        "summary_en": i["summary_en"],
                        "severity": i["severity"],
                        "status": "open",
                        "is_ai_extracted": False,
                    }
                    for i in issues
                ],
            )
        if request.url.path == "/rest/v1/complaint_history" and request.method == "POST":
            return httpx.Response(201, json=[{"id": "50505050-5050-4050-8050-505050505050"}])
        return httpx.Response(404)

    with _make_mock_client(handler) as api:
        headers = {"Authorization": "Bearer citizen-a-token"}

        # Missing content rejected
        assert api.post("/api/v1/complaints", headers=headers, json={}).status_code == 422

        # Unpaired lat/lng rejected
        assert (
            api.post(
                "/api/v1/complaints",
                headers=headers,
                json={"description_en": "Drain leak", "latitude": 17.38},
            ).status_code
            == 422
        )

        # Spoofed citizen_id / status rejected
        assert (
            api.post(
                "/api/v1/complaints",
                headers=headers,
                json={
                    "description_en": "Drain leak",
                    "citizen_id": CITIZEN_B_ID,
                },
            ).status_code
            == 422
        )

        # Valid bilingual multi-issue complaint succeeds
        created = api.post(
            "/api/v1/complaints",
            headers=headers,
            json={
                "description_en": "Drain overflow and broken streetlight",
                "description_te": "డ్రైనేజీ పొంగిపొర్లుతోంది మరియు వీధి దీపం పనిచేయడం లేదు",
                "original_language": "mixed",
                "latitude": 17.375,
                "longitude": 78.425,
                "area_classification": "urban",
                "issues": [
                    {
                        "category_label": "drainage",
                        "summary_en": "Blocked drain",
                        "severity": "high",
                    },
                    {
                        "category_label": "streetlights",
                        "summary_en": "Dark street corner",
                        "severity": "medium",
                    },
                ],
            },
        )
        assert created.status_code == 201
        data = created.json()
        assert data["reference_code"] == "PV-2026-AABBCCDD"
        assert len(data["issues"]) == 2
        assert captured_auth_headers == ["Bearer citizen-a-token"]


def test_rls_hidden_complaint_returns_404_and_evidence_validation() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/auth/v1/user":
            token = request.headers["Authorization"]
            uid = CITIZEN_A_ID if "token-a" in token else CITIZEN_B_ID
            return httpx.Response(200, json={"id": uid})
        if request.url.path == "/rest/v1/profiles":
            uid = CITIZEN_A_ID if "token-a" in request.headers["Authorization"] else CITIZEN_B_ID
            return httpx.Response(200, json=[{"id": uid, "role": "citizen", "is_active": True}])
        if request.url.path == "/rest/v1/complaints":
            # Simulate PostgreSQL RLS returning empty set for Citizen B
            if "token-b" in request.headers["Authorization"]:
                return httpx.Response(200, json=[])
            return httpx.Response(
                200,
                json=[
                    {
                        "id": COMPLAINT_ID,
                        "reference_code": "PV-2026-12345678",
                        "citizen_id": CITIZEN_A_ID,
                        "description_en": "Water leak",
                        "original_language": "en",
                        "structured_categories": [],
                        "area_classification": "urban",
                        "source_channel": "web",
                        "priority": "medium",
                        "status": "submitted",
                    }
                ],
            )
        if request.url.path == "/rest/v1/complaint_issues":
            return httpx.Response(200, json=[])
        if request.url.path == "/rest/v1/complaint_history":
            return httpx.Response(200, json=[])
        return httpx.Response(404)

    with _make_mock_client(handler) as api:
        # Citizen B gets 404 when RLS hides Citizen A's complaint
        denied = api.get(
            f"/api/v1/complaints/{COMPLAINT_ID}",
            headers={"Authorization": "Bearer token-b"},
        )
        assert denied.status_code == 404

        # Citizen A sees status endpoint cleanly
        status_res = api.get(
            f"/api/v1/complaints/{COMPLAINT_ID}/status",
            headers={"Authorization": "Bearer token-a"},
        )
        assert status_res.status_code == 200
        assert status_res.json()["status"] == "submitted"

        # Valid JPEG before photo succeeds with safe sanitized path
        ok_ev = api.post(
            f"/api/v1/complaints/{COMPLAINT_ID}/evidence/validate",
            headers={"Authorization": "Bearer token-a"},
            json={
                "filename": "../../my photo!!.jpeg",
                "mime_type": "image/jpeg",
                "file_size_bytes": 204800,
                "evidence_stage": "before",
            },
        )
        assert ok_ev.status_code == 200
        body = ok_ev.json()
        assert body["bucket"] == "complaint-evidence"
        assert body["is_public"] is False
        assert ".." not in body["storage_path"]
        assert body["storage_path"].startswith(f"{CITIZEN_A_ID}/{COMPLAINT_ID}/before/")
        assert body["storage_path"].endswith(".jpg")

        # Invalid MIME type -> 415
        bad_mime = api.post(
            f"/api/v1/complaints/{COMPLAINT_ID}/evidence/validate",
            headers={"Authorization": "Bearer token-a"},
            json={
                "filename": "script.exe",
                "mime_type": "application/x-msdownload",
                "file_size_bytes": 1000,
                "evidence_stage": "before",
            },
        )
        assert bad_mime.status_code == 415

        # Oversized file (>10 MiB) -> 413
        too_big = api.post(
            f"/api/v1/complaints/{COMPLAINT_ID}/evidence/validate",
            headers={"Authorization": "Bearer token-a"},
            json={
                "filename": "big.png",
                "mime_type": "image/png",
                "file_size_bytes": 20_000_000,
                "evidence_stage": "before",
            },
        )
        assert too_big.status_code == 413

        # Citizen cannot upload official 'after' / 'inspection' stage -> 403
        bad_stage = api.post(
            f"/api/v1/complaints/{COMPLAINT_ID}/evidence/validate",
            headers={"Authorization": "Bearer token-a"},
            json={
                "filename": "after.png",
                "mime_type": "image/png",
                "file_size_bytes": 1024,
                "evidence_stage": "after",
            },
        )
        assert bad_stage.status_code == 403


def test_health_reports_unreachable_when_supabase_configured_but_offline() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused", request=request)

    settings = _configured_settings()
    client = SupabaseClient(settings, transport=httpx.MockTransport(handler))
    import asyncio

    status_result = asyncio.run(client.check_connectivity())
    assert status_result == "unreachable"
    assert UUID(CITIZEN_A_ID) != UUID(CITIZEN_B_ID)


@pytest.fixture(autouse=True)
def _noop_fixture() -> Iterator[None]:
    yield
