"""Comprehensive tests for Phase 8 Multimodal Vision & EXIF-safe evidence pipeline."""

from __future__ import annotations

import io
import json
from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.core.config import Settings, get_settings
from app.core.database import SupabaseClient, get_supabase_client
from app.main import create_app
from app.vision.comparison import compare_before_after_assessments
from app.vision.gemini_vision import GeminiVisionProvider, VisionNotConfiguredError
from app.vision.image_preprocessing import sanitize_and_preprocess_image
from app.vision.image_validation import validate_image_bytes
from app.vision.schemas import ImageValidationError
from app.vision.service import VisionIntelligenceService, get_vision_service

CITIZEN_ID = "11111111-1111-4111-8111-111111111111"
OFFICER_ID = "22222222-2222-4222-8222-222222222222"


def _make_image_bytes(
    fmt: str = "JPEG",
    size: tuple[int, int] = (200, 150),
    *,
    with_gps_exif: bool = False,
) -> bytes:
    img = Image.new("RGB", size, color=(40, 120, 200))
    buf = io.BytesIO()
    if fmt == "JPEG" and with_gps_exif:
        exif = img.getexif()
        exif[274] = 6  # Orientation = Rotate 90 CW
        exif[34853] = {1: "N", 2: (16.0, 30.0, 0.0)}  # GPSInfo tag
        img.save(buf, format="JPEG", exif=exif.tobytes())
    else:
        img.save(buf, format=fmt)
    return buf.getvalue()


class _FakeGeminiClient:
    def __init__(self, payload: dict) -> None:
        self._payload = payload
        self.models = self

    def generate_content(self, *, model: str, contents, config):  # noqa: ANN001
        return SimpleNamespace(text=json.dumps(self._payload))


def _make_client(vision_service: VisionIntelligenceService) -> TestClient:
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

    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_vision_service] = lambda: vision_service
    app.dependency_overrides[get_supabase_client] = lambda: SupabaseClient(
        settings, transport=httpx.MockTransport(handler)
    )
    return TestClient(app)


def test_accepts_valid_jpeg_png_webp() -> None:
    for fmt, expected_mime in (
        ("JPEG", "image/jpeg"),
        ("PNG", "image/png"),
        ("WEBP", "image/webp"),
    ):
        data = _make_image_bytes(fmt=fmt)
        pil_fmt, mime, _, w, h = validate_image_bytes(data)
        assert pil_fmt == fmt
        assert mime == expected_mime
        assert (w, h) == (200, 150)


def test_rejects_spoofed_pdf_corrupted_and_tiny_images() -> None:
    # PDF masquerading as JPEG
    with pytest.raises(ImageValidationError, match="PDF/DOCX"):
        validate_image_bytes(b"%PDF-1.7 fake document content here")

    # Corrupted JPEG signature
    with pytest.raises(ImageValidationError):
        validate_image_bytes(b"\xff\xd8\xff\xe0" + b"corrupt-bytes-0123456789")

    # Too small dimensions
    with pytest.raises(ImageValidationError, match="dimensions"):
        validate_image_bytes(_make_image_bytes(size=(32, 32)))


def test_strips_exif_gps_normalizes_orientation_and_uses_uuid_filename() -> None:
    raw = _make_image_bytes(fmt="JPEG", size=(200, 150), with_gps_exif=True)
    clean_bytes, meta = sanitize_and_preprocess_image(
        raw,
        owner_id="user-abc",
        complaint_id="cmp-123",
    )
    assert meta.exif_stripped is True
    assert meta.orientation_normalized is True
    assert meta.embedded_gps_removed is True
    # Rotated 90 deg -> dimensions swapped (150 x 200)
    assert (meta.sanitized_width_px, meta.sanitized_height_px) == (150, 200)
    assert meta.storage_object_key.startswith("user-abc/cmp-123/")
    assert meta.safe_filename.endswith(".jpg")

    with Image.open(io.BytesIO(clean_bytes)) as reloaded:
        exif = reloaded.getexif()
        assert 34853 not in exif  # GPSInfo stripped!
        assert 274 not in exif  # Orientation tag stripped!


def test_unconfigured_vision_returns_503_honestly() -> None:
    unconfigured = VisionIntelligenceService(
        Settings(_env_file=None, app_env="test", gemini_api_key=None)
    )
    with pytest.raises(VisionNotConfiguredError):
        unconfigured.analyze_complaint_photo(_make_image_bytes(), owner_id=CITIZEN_ID)

    client = _make_client(unconfigured)
    status_res = client.get("/api/v1/vision/status")
    assert status_res.status_code == 200
    assert status_res.json()["configured"] is False
    assert status_res.json()["photos_required"] is False

    res = client.post(
        "/api/v1/vision/analyze",
        files={"file": ("drain.jpg", _make_image_bytes(), "image/jpeg")},
        headers={"Authorization": "Bearer citizen-tok"},
    )
    assert res.status_code == 503


def test_mocked_gemini_vision_uncertainty_daylight_streetlight_and_health_signal() -> None:
    fake_payload = {
        "detected_categories": ["drainage", "streetlight"],
        "observations": [
            {
                "finding": "standing_water",
                "description": "Water accumulation is visible near a drainage opening.",
                "model_score": 0.84,
            },
            {
                "finding": "lamp_fixture",
                "description": "Streetlight fixture visible during daylight.",
                "model_score": 0.52,
            },
        ],
        "lighting_condition": "daylight",
        "limitations": ["Exact underground blockage cause is not visible."],
        "inspection_recommended": True,
    }
    provider = GeminiVisionProvider(
        client=_FakeGeminiClient(fake_payload),
        model="gemini-vision-test",
    )
    svc = VisionIntelligenceService(provider=provider)
    result = svc.analyze_complaint_photo(
        _make_image_bytes(with_gps_exif=True),
        owner_id=CITIZEN_ID,
        complaint_id="cmp-1",
        citizen_statement="Drainage blocked near school and streetlight broken",
        reported_categories=["drainage", "road_damage"],
        lighting_hint="daylight",
    )
    assert result.confidence_label == "estimated_model_score"
    assert result.human_review_required is True
    assert result.is_medical_diagnosis is False
    assert result.declares_outbreak is False
    assert result.exif_stripped is True
    assert result.relevant_reported_issues == ["drainage"]
    assert result.environmental_signals  # Agent 5 triggered for drainage
    joined_notes = " ".join(result.limitations).lower()
    assert "daylight" in joined_notes
    assert "uncalibrated" in joined_notes


def test_before_after_comparison_and_rbac() -> None:
    before_provider = GeminiVisionProvider(
        client=_FakeGeminiClient(
            {
                "detected_categories": ["garbage"],
                "observations": [
                    {
                        "finding": "accumulated_waste",
                        "description": "Waste pile visible near road.",
                        "model_score": 0.81,
                    }
                ],
                "lighting_condition": "daylight",
                "limitations": [],
                "inspection_recommended": True,
            }
        ),
        model="test-model",
    )
    after_provider = GeminiVisionProvider(
        client=_FakeGeminiClient(
            {
                "detected_categories": [],
                "observations": [],
                "lighting_condition": "daylight",
                "limitations": [],
                "inspection_recommended": False,
            }
        ),
        model="test-model",
    )
    before = VisionIntelligenceService(provider=before_provider).analyze_complaint_photo(
        _make_image_bytes(), owner_id=CITIZEN_ID, complaint_id="cmp-99"
    )
    after = VisionIntelligenceService(provider=after_provider).analyze_complaint_photo(
        _make_image_bytes(), owner_id=CITIZEN_ID, complaint_id="cmp-99"
    )

    comp = compare_before_after_assessments(
        complaint_id="cmp-99", before=before, after=after, officer_confirmed=False
    )
    assert comp.resolved_category_candidates == ["garbage"]
    assert comp.can_mark_resolved is False
    assert comp.human_review_required is True

    # API RBAC: citizen cannot invoke /compare
    client = _make_client(VisionIntelligenceService(provider=before_provider))
    body = {
        "complaint_id": "cmp-99",
        "before_assessment": before.model_dump(mode="json"),
        "after_assessment": after.model_dump(mode="json"),
        "officer_confirmed": True,
    }
    assert (
        client.post(
            "/api/v1/vision/compare",
            json=body,
            headers={"Authorization": "Bearer citizen-tok"},
        ).status_code
        == 403
    )
    ok = client.post(
        "/api/v1/vision/compare",
        json=body,
        headers={"Authorization": "Bearer officer-tok"},
    )
    assert ok.status_code == 200
    assert ok.json()["can_mark_resolved"] is True
