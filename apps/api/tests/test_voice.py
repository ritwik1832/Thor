"""Automated tests for Phase 4 audio utils, Sarvam STT/TTS mocks, and WebSocket security."""

from __future__ import annotations

import base64
import json
from uuid import UUID

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints.voice import _classify_auth_db_error, get_stt_stream_factory
from app.core.config import Settings, get_settings
from app.core.database import DatabaseError, SupabaseClient, get_supabase_client
from app.main import create_app
from app.voice.audio_utils import (
    AudioFormatError,
    chunk_pcm_bytes,
    decode_base64_pcm,
    float32_to_int16_pcm,
    int16_pcm_to_samples,
    resample_int16_pcm,
)
from app.voice.config import EXPECTED_100MS_CHUNK_BYTES
from app.voice.sarvam_stt import (
    SarvamSttError,
    SarvamSttStream,
    build_sarvam_stt_url,
    normalize_sarvam_event,
)
from app.voice.sarvam_tts import SarvamTtsClient, SarvamTtsError, validate_v4_speaker
from app.voice.websocket_manager import SessionLimitError, VoiceSessionManager

CITIZEN_ID = "11111111-1111-4111-8111-111111111111"


def _voice_settings(*, configured: bool = True) -> Settings:
    return Settings(
        _env_file=None,
        app_env="test",
        log_level="WARNING",
        supabase_url="https://example.supabase.co",
        supabase_publishable_key="sb_publishable_test",
        supabase_service_role_key="service-role-test",
        sarvam_api_key="sarvam-test-secret" if configured else None,
        sarvam_stt_model="saaras:v4",
        sarvam_stt_stream_type="fast",
        sarvam_stt_mode="codemix",
        sarvam_tts_model="bulbul:v4-flash",
        sarvam_tts_telugu_speaker="ananya_te_warm" if configured else None,
        sarvam_tts_english_speaker="simran_en_customer" if configured else None,
    )


def _mock_supabase_handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/auth/v1/user":
        if "good-token" in request.headers.get("Authorization", ""):
            return httpx.Response(200, json={"id": CITIZEN_ID, "email": "citizen@test.local"})
        return httpx.Response(401, json={"error": "invalid_token"})
    if request.url.path == "/rest/v1/profiles":
        return httpx.Response(200, json=[{"id": CITIZEN_ID, "role": "citizen", "is_active": True}])
    if request.url.path == "/rest/v1/voice_sessions" and request.method == "POST":
        body = json.loads(request.content.decode())
        assert body["raw_audio_retained"] is False
        return httpx.Response(
            201,
            json=[
                {
                    "id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
                    "session_code": "VS-2026-12345678",
                    "language": body["language"],
                    "duration_seconds": body["duration_seconds"],
                    "transcript_consent_given": body["transcript_consent_given"],
                    "transcript_confirmed": body["transcript_confirmed"],
                    "raw_audio_retained": False,
                    "session_status": "completed",
                }
            ],
        )
    return httpx.Response(404)


def test_pcm_conversion_resampling_and_100ms_chunking() -> None:
    # 1 second of 48 kHz mono audio -> 16 kHz must yield 16,000 samples (32,000 bytes)
    samples_48k = [0.5 if i % 6 < 3 else -0.5 for i in range(48_000)]
    pcm_48k = float32_to_int16_pcm(samples_48k)
    assert len(pcm_48k) == 48_000 * 2

    pcm_16k = resample_int16_pcm(pcm_48k, src_rate=48_000, dst_rate=16_000)
    assert len(pcm_16k) == 16_000 * 2

    chunks = chunk_pcm_bytes(pcm_16k, sample_rate=16_000, chunk_ms=100)
    assert len(chunks) == 10
    assert all(len(c) == EXPECTED_100MS_CHUNK_BYTES for c in chunks)

    # Clamping bounds check
    clamped = int16_pcm_to_samples(float32_to_int16_pcm([-2.5, 0.0, 2.5]))
    assert clamped == [-32768, 0, 32767]

    # Reject misaligned odd-byte PCM and invalid base64
    with pytest.raises(AudioFormatError):
        decode_base64_pcm(base64.b64encode(b"\x01\x02\x03").decode())
    with pytest.raises(AudioFormatError):
        decode_base64_pcm("!!!not-base64!!!")


def test_sarvam_url_and_event_normalization() -> None:
    url = build_sarvam_stt_url(
        language_code="te-IN",
        model="saaras:v4",
        stream_type="fast",
        mode="codemix",
    )
    assert url.startswith("wss://api.sarvam.ai/speech-to-text-realtime/ws?")
    assert "model=saaras%3Av4" in url
    assert "language_code=te-IN" in url
    assert "sample_rate=16000" in url
    assert "encoding=linear16" in url

    partials = normalize_sarvam_event(
        {"event": "transcript.partial", "transcript": "మా ఊరిలో", "language_code": "te-IN"}
    )
    assert partials == [{"event": "transcript_partial", "text": "మా ఊరిలో", "language_code": "te-IN"}]

    finals = normalize_sarvam_event(
        {
            "event": "transcript.final",
            "transcript": "మా ఊరిలో డ్రైనేజీ బ్లాక్ అయింది.",
            "language_code": "te-IN",
        }
    )
    assert finals[0] == {"event": "language_detected", "language_code": "te-IN"}
    assert finals[1]["event"] == "transcript_final"


def test_tts_synthesis_speaker_validation_and_errors() -> None:
    with pytest.raises(SarvamTtsError) as missing_exc:
        validate_v4_speaker(None, "bulbul:v4-flash", "te-IN")
    assert missing_exc.value.code == "speaker_not_configured"

    with pytest.raises(SarvamTtsError) as legacy_exc:
        validate_v4_speaker("shubh", "bulbul:v4-flash", "en-IN")
    assert legacy_exc.value.code == "invalid_speaker"

    fake_wav = b"RIFF\x24\x00\x00\x00WAVEfmt "

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == httpx.URL("https://api.sarvam.ai/text-to-speech")
        assert request.headers["api-subscription-key"] == "sarvam-test-secret"
        body = json.loads(request.content.decode())
        assert body["model"] == "bulbul:v4-flash"
        if body["text"] == "quota":
            return httpx.Response(429, json={"error": {"message": "quota exceeded"}})
        return httpx.Response(200, json={"audios": [base64.b64encode(fake_wav).decode()]})

    import asyncio

    client = SarvamTtsClient(
        api_key="sarvam-test-secret",
        model="bulbul:v4-flash",
        transport=httpx.MockTransport(handler),
    )
    audio, mime = asyncio.run(
        client.synthesize(
            text="మా ఊరిలో డ్రైనేజీ బ్లాక్ అయింది.",
            language_code="te-IN",
            speaker="ananya_te_warm",
        )
    )
    assert audio == fake_wav
    assert mime == "audio/wav"

    with pytest.raises(SarvamTtsError) as quota_exc:
        asyncio.run(
            client.synthesize(text="quota", language_code="en-IN", speaker="simran_en_customer")
        )
    assert quota_exc.value.status_code == 429


def test_voice_status_confirm_and_session_consent_enforcement() -> None:
    settings = _voice_settings(configured=True)
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_supabase_client] = lambda: SupabaseClient(
        settings, transport=httpx.MockTransport(_mock_supabase_handler)
    )

    with TestClient(app) as api:
        st = api.get("/api/v1/voice/status")
        assert st.status_code == 200
        body = st.json()
        assert body["stt_configured"] is True
        assert body["raw_audio_stored"] is False
        assert "sarvam-test-secret" not in st.text

        confirm_te = api.post(
            "/api/v1/voice/confirm",
            json={"transcript": "మా ఊరిలో డ్రైనేజీ బ్లాక్ అయింది.", "language_code": "auto"},
        )
        assert confirm_te.status_code == 200
        assert confirm_te.json()["language_code"] == "te-IN"
        assert confirm_te.json()["complaint_registered"] is False
        assert confirm_te.json()["ai_analysis_performed"] is False

        # Refuse saving transcript without consent + confirmation
        unconfirmed = api.post(
            "/api/v1/voice/sessions",
            headers={"Authorization": "Bearer good-token"},
            json={
                "language": "te",
                "duration_seconds": 12,
                "transcript_consent_given": True,
                "transcript_confirmed": False,
                "transcript_text": "draft",
            },
        )
        assert unconfirmed.status_code == 400

        # Allow saving confirmed + consented metadata with raw_audio_retained=False
        confirmed = api.post(
            "/api/v1/voice/sessions",
            headers={"Authorization": "Bearer good-token"},
            json={
                "language": "te",
                "duration_seconds": 12,
                "transcript_consent_given": True,
                "transcript_confirmed": True,
                "transcript_text": "మా ఊరిలో డ్రైనేజీ బ్లాక్ అయింది.",
            },
        )
        assert confirmed.status_code == 201
        assert confirmed.json()["raw_audio_retained"] is False


class _FakeSttStream:
    def __init__(self, events=None, fail_connect: SarvamSttError | None = None):
        self._events = list(events or [])
        self._fail_connect = fail_connect
        self.sent_chunks = 0
        self.closed = False

    async def connect(self) -> None:
        if self._fail_connect:
            raise self._fail_connect

    async def send_pcm_chunk(self, pcm_bytes: bytes) -> None:
        assert len(pcm_bytes) > 0
        self.sent_chunks += 1

    async def flush_and_end(self) -> None:
        self._events.append({"event": "session_completed"})

    async def receive_events(self):
        if self._events:
            return [self._events.pop(0)]
        import asyncio

        await asyncio.sleep(5)
        return []

    async def close(self) -> None:
        self.closed = True


def test_websocket_auth_rejection_and_transcript_forwarding() -> None:
    settings = _voice_settings(configured=True)
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_supabase_client] = lambda: SupabaseClient(
        settings, transport=httpx.MockTransport(_mock_supabase_handler)
    )
    fake_stream = _FakeSttStream(
        events=[
            {"event": "transcript_partial", "text": "మా ఊరిలో", "language_code": "te-IN"},
            {"event": "language_detected", "language_code": "te-IN"},
            {
                "event": "transcript_final",
                "text": "మా ఊరిలో డ్రైనేజీ బ్లాక్ అయింది.",
                "language_code": "te-IN",
            },
        ]
    )
    app.dependency_overrides[get_stt_stream_factory] = lambda: lambda **_kw: fake_stream

    with TestClient(app) as api:
        # Unauthorized token rejected
        with api.websocket_connect("/api/v1/voice/stream") as ws:
            ws.send_text(json.dumps({"event": "authenticate", "access_token": "bad-token-12345"}))
            err = ws.receive_json()
            assert err["event"] == "voice_error"
            assert err["code"] == "unauthorized"

        # Authorized session streams PCM and receives partial + final transcripts
        with api.websocket_connect("/api/v1/voice/stream") as ws:
            ws.send_text(json.dumps({"event": "authenticate", "access_token": "good-token-12345"}))
            assert ws.receive_json()["event"] == "authenticated"
            assert ws.receive_json()["event"] == "ready"
            ws.send_text(json.dumps({"event": "start", "language_code": "auto"}))
            assert ws.receive_json()["event"] == "session_started"

            pcm = base64.b64encode(b"\x00\x00" * 1600).decode()
            ws.send_text(json.dumps({"event": "audio", "audio": pcm}))

            received = [ws.receive_json() for _ in range(3)]
            events = [m["event"] for m in received]
            assert "transcript_partial" in events
            assert "language_detected" in events
            assert "transcript_final" in events

            ws.send_text(json.dumps({"event": "stop"}))
            done = ws.receive_json()
            assert done["event"] == "session_completed"

        assert fake_stream.closed is True


def test_session_manager_enforces_limits_and_releases() -> None:
    from app.voice.config import VoiceLimits

    mgr = VoiceSessionManager(
        VoiceLimits(max_session_seconds=1, max_concurrent_sessions_per_user=2)
    )
    uid = UUID(CITIZEN_ID)
    h1 = mgr.acquire(uid)
    h2 = mgr.acquire(uid)
    with pytest.raises(SessionLimitError):
        mgr.acquire(uid)
    # Releasing the same handle twice is idempotent and must not free h2
    mgr.release(uid, h1)
    mgr.release(uid, h1)
    assert mgr.active_count(uid) == 1
    mgr.release(uid, h2)
    assert mgr.active_count(uid) == 0


def test_sarvam_stt_distinguishes_http_error_codes_and_redacts_key() -> None:
    import asyncio
    from types import SimpleNamespace

    from websockets.exceptions import InvalidStatus

    secret = "sk-should-never-leak-123456"
    cases = [
        (401, "unauthorized", b'{"error":{"message":"invalid key sk-should-never-leak-123456"}}'),
        (403, "forbidden", b'{"message":"plan does not allow streaming"}'),
        (422, "invalid_request", b'{"detail":"bad sample rate sk-should-never-leak-123456"}'),
        (429, "quota_unavailable", b'{"message":"rate limit exceeded"}'),
        (500, "provider_server_error", b'{"message":"internal server error"}'),
    ]

    for status_code, expected_code, body in cases:

        async def _reject(*_args, _status=status_code, _body=body, **_kwargs):
            response = SimpleNamespace(status_code=_status, body=_body)
            raise InvalidStatus(response)  # type: ignore[arg-type]

        stream = SarvamSttStream(api_key=secret, connector=_reject)
        with pytest.raises(SarvamSttError) as exc_info:
            asyncio.run(stream.connect())

        assert exc_info.value.code == expected_code
        assert exc_info.value.status_code == status_code
        assert secret not in exc_info.value.message


def test_websocket_reports_missing_profiles_schema_clearly() -> None:
    # Direct classification check across auth/profile HTTP status codes
    assert _classify_auth_db_error(DatabaseError("bad token", 401))[0] == "unauthorized"
    assert _classify_auth_db_error(DatabaseError("denied", 403))[0] == "forbidden"
    code_404, msg_404, close_404 = _classify_auth_db_error(DatabaseError("not found", 404))
    assert code_404 == "schema_not_ready"
    assert "public.profiles" in msg_404
    assert close_404 == 1011
    assert _classify_auth_db_error(DatabaseError("too many", 429))[0] == "rate_limited"

    # End-to-end WS test when remote Supabase /rest/v1/profiles returns HTTP 404
    def missing_profiles_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/auth/v1/user":
            return httpx.Response(200, json={"id": CITIZEN_ID, "email": "citizen@test.local"})
        if request.url.path == "/rest/v1/profiles":
            return httpx.Response(
                404,
                json={"code": "PGRST205", "message": "Could not find the table 'public.profiles'"},
            )
        return httpx.Response(404)

    settings = _voice_settings(configured=True)
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_supabase_client] = lambda: SupabaseClient(
        settings, transport=httpx.MockTransport(missing_profiles_handler)
    )
    app.dependency_overrides[get_stt_stream_factory] = lambda: lambda **_kw: _FakeSttStream()

    with TestClient(app) as api, api.websocket_connect("/api/v1/voice/stream") as ws:
        ws.send_text(json.dumps({"event": "authenticate", "access_token": "good-token-12345"}))
        err = ws.receive_json()
        assert err["event"] == "voice_error"
        assert err["code"] == "service_unavailable"
        assert "public.profiles" in err["message"]
        assert "502" in err["message"]


def test_websocket_drains_final_on_stop_and_dedupes_start() -> None:
    import asyncio

    class _FlushSttStream(_FakeSttStream):
        def __init__(self) -> None:
            super().__init__(events=[{"event": "session_started", "session_id": "srv-1"}])
            self.flushed = False
            self._ready = asyncio.Event()
            self._ready.set()

        async def flush_and_end(self) -> None:
            self.flushed = True
            self._events.append(
                {
                    "event": "transcript_final",
                    "text": "మా గ్రామంలో drainage block అయింది.",
                    "language_code": "te-IN",
                }
            )
            self._events.append({"event": "session_completed"})
            self._ready.set()

        async def receive_events(self):
            while not self._events:
                self._ready.clear()
                await self._ready.wait()
            return [self._events.pop(0)]

    settings = _voice_settings(configured=True)
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_supabase_client] = lambda: SupabaseClient(
        settings, transport=httpx.MockTransport(_mock_supabase_handler)
    )
    stream = _FlushSttStream()
    app.dependency_overrides[get_stt_stream_factory] = lambda: lambda **_kw: stream

    with TestClient(app) as api, api.websocket_connect("/api/v1/voice/stream") as ws:
        ws.send_text(json.dumps({"event": "authenticate", "access_token": "good-token-12345"}))
        assert ws.receive_json()["event"] == "authenticated"
        assert ws.receive_json()["event"] == "ready"
        ws.send_text(json.dumps({"event": "start", "language_code": "te-IN"}))
        assert ws.receive_json()["event"] == "session_started"

        pcm = base64.b64encode(b"\x00\x00" * 1600).decode()
        ws.send_text(json.dumps({"event": "audio", "audio": pcm}))
        ws.send_text(json.dumps({"event": "stop"}))

        drained = []
        for _ in range(5):
            msg = ws.receive_json()
            drained.append(msg)
            if msg["event"] == "session_completed":
                break

        events = [m["event"] for m in drained]
        assert "session_started" not in events
        assert "transcript_final" in events
        assert events.count("session_completed") == 1
        assert stream.flushed is True
        assert stream.closed is True
