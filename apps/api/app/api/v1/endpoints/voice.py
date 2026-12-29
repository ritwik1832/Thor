"""Real-time multilingual voice endpoints (Sarvam Saaras v4 STT & Bulbul v4 Flash TTS)."""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import time
from datetime import UTC, datetime
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.core.database import DatabaseError, SupabaseClient, get_supabase_client
from app.core.security import AuthenticatedUser, get_current_user
from app.services.provider_config import ProviderNotConfiguredError, get_sarvam_config
from app.voice.audio_utils import AudioFormatError, decode_base64_pcm
from app.voice.config import VOICE_LIMITS, resolve_tts_speaker
from app.voice.sarvam_stt import SarvamSttError, SarvamSttStream
from app.voice.sarvam_tts import SarvamTtsClient, SarvamTtsError
from app.voice.schemas import (
    ClientAudioEvent,
    ClientAuthEvent,
    ClientStartEvent,
    VoiceConfirmationRequest,
    VoiceConfirmationResponse,
    VoiceSessionRecordRequest,
    VoiceSessionRecordResponse,
    VoiceSpeakRequest,
    VoiceStatusResponse,
)
from app.voice.service import build_confirmation_prompt, build_voice_status
from app.voice.websocket_manager import SessionLimitError, voice_session_manager

logger = logging.getLogger("prajavoice.voice.api")
router = APIRouter(prefix="/voice", tags=["voice"])


def _origin_allowed(websocket: WebSocket, settings: Settings) -> bool:
    """Validate WebSocket Origin header against configured CORS origins."""
    origin = websocket.headers.get("origin")
    if not origin:
        # Allow non-browser test/CLI clients without Origin header
        return True
    return origin.rstrip("/") in {o.rstrip("/") for o in settings.cors_origins}


async def _send_event(websocket: WebSocket, payload: dict) -> None:
    await websocket.send_text(json.dumps(payload))


def _classify_auth_db_error(exc: DatabaseError) -> tuple[str, str, int]:
    """Map Supabase auth/profile lookup errors to safe WS error code, message, and close code."""
    if exc.status_code == 401:
        return ("unauthorized", exc.message, 4401)
    if exc.status_code == 403:
        return ("forbidden", exc.message, 4403)
    if exc.status_code == 404:
        return (
            "schema_not_ready",
            (
                "Voice authentication profile lookup failed (HTTP 404). "
                "Verify Supabase migrations (public.profiles table) are applied."
            ),
            1011,
        )
    if exc.status_code == 429:
        return (
            "rate_limited",
            "Authentication service rate limit reached (HTTP 429). Please retry shortly.",
            4429,
        )
    if exc.status_code == 502:
        return (
            "service_unavailable",
            (
                "Voice authentication profile lookup failed (HTTP 502 from Supabase PostgREST). "
                "Verify Supabase migrations (public.profiles table) are applied."
            ),
            1011,
        )
    return ("service_unavailable", exc.message, 1011)


async def _authenticate_ws_token(
    token: str,
    db: SupabaseClient,
) -> tuple[UUID, str]:
    """Verify WebSocket Bearer token using existing Supabase Auth + profiles lookup."""
    auth_user = await db.get_auth_user(token)
    user_id = UUID(str(auth_user["id"]))
    rows = await db.select(
        "profiles",
        params={"select": "id,role,is_active", "id": f"eq.{user_id}", "limit": "1"},
        user_token=token,
    )
    if not rows or not rows[0].get("is_active", False):
        raise PermissionError("Authenticated user profile not found or inactive.")
    return user_id, str(rows[0].get("role", "citizen"))


@router.get(
    "/status",
    response_model=VoiceStatusResponse,
    summary="Public voice integration readiness (zero secrets exposed)",
)
async def voice_status(settings: Settings = Depends(get_settings)) -> VoiceStatusResponse:
    """Return honest configuration flags for Sarvam AI STT/TTS."""
    return build_voice_status(settings)


@router.post(
    "/confirm",
    response_model=VoiceConfirmationResponse,
    summary="Build deterministic Telugu/English confirmation prompt",
)
async def voice_confirm(payload: VoiceConfirmationRequest) -> VoiceConfirmationResponse:
    """Generate a deterministic read-back confirmation without claiming AI analysis."""
    return build_confirmation_prompt(payload.transcript, payload.language_code)


@router.post(
    "/speak",
    summary="Synthesize speech with Sarvam AI Bulbul v4 Flash",
    responses={200: {"content": {"audio/wav": {}}}},
)
async def voice_speak(
    payload: VoiceSpeakRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> Response:
    """Convert confirmed text (up to 2500 chars) to playable WAV audio via Sarvam AI."""
    _ = user  # Authenticated citizen/officer required to protect provider quota
    try:
        sarvam_cfg = get_sarvam_config(settings)
    except ProviderNotConfiguredError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    speaker = resolve_tts_speaker(settings, payload.language_code, payload.speaker)
    tts_client = SarvamTtsClient(api_key=sarvam_cfg.api_key, model=sarvam_cfg.tts_model)

    try:
        audio_bytes, media_type = await tts_client.synthesize(
            text=payload.text,
            language_code=payload.language_code,
            speaker=speaker,
            pace=payload.pace,
            speech_sample_rate=payload.speech_sample_rate,
        )
    except SarvamTtsError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return Response(
        content=audio_bytes,
        media_type=media_type,
        headers={"Cache-Control": "no-store", "X-Voice-Model": sarvam_cfg.tts_model},
    )


@router.post(
    "/sessions",
    response_model=VoiceSessionRecordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record consent-gated voice session metadata (no raw audio)",
)
async def record_voice_session(
    payload: VoiceSessionRecordRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: SupabaseClient = Depends(get_supabase_client),
    settings: Settings = Depends(get_settings),
) -> VoiceSessionRecordResponse:
    """Persist voice session metadata; transcripts require BOTH consent and confirmation."""
    if payload.transcript_text and not (
        payload.transcript_consent_given and payload.transcript_confirmed
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transcripts cannot be saved without both explicit consent and confirmation.",
        )

    now_iso = datetime.now(UTC).isoformat()
    row_body = {
        "citizen_id": str(user.id),
        "language": payload.language,
        "stt_provider": f"sarvam:{settings.sarvam_stt_model}",
        "tts_provider": f"sarvam:{settings.sarvam_tts_model}",
        "duration_seconds": payload.duration_seconds,
        "transcript_consent_given": payload.transcript_consent_given,
        "transcript_confirmed": payload.transcript_confirmed,
        "confirmed_at": now_iso if payload.transcript_confirmed else None,
        "transcript_text": (
            payload.transcript_text.strip()
            if (
                payload.transcript_text
                and payload.transcript_consent_given
                and payload.transcript_confirmed
            )
            else None
        ),
        "raw_audio_retained": False,
        "ended_at": now_iso,
        "session_status": "completed",
    }

    try:
        rows = await db.insert("voice_sessions", row_body, user_token=user.access_token)
    except DatabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return VoiceSessionRecordResponse(**rows[0])


def _default_stt_stream_factory(
    *,
    api_key: str,
    language_code: str,
    model: str,
    stream_type: str,
    mode: str,
    sample_rate: int,
) -> SarvamSttStream:
    return SarvamSttStream(
        api_key=api_key,
        language_code=language_code,
        model=model,
        stream_type=stream_type,
        mode=mode,
        sample_rate=sample_rate,
    )


def get_stt_stream_factory():
    """Injectable factory for unit tests."""
    return _default_stt_stream_factory


@router.websocket("/stream")
async def voice_stream_proxy(
    websocket: WebSocket,
    settings: Settings = Depends(get_settings),
    db: SupabaseClient = Depends(get_supabase_client),
    stt_factory=Depends(get_stt_stream_factory),
) -> None:
    """Authenticated WebSocket proxy: Browser -> FastAPI -> Sarvam Saaras v4 Realtime."""
    if not _origin_allowed(websocket, settings):
        await websocket.close(code=4403, reason="Origin not allowed.")
        return

    await websocket.accept()
    user_id: UUID | None = None
    session_handle: str | None = None
    stt_stream: SarvamSttStream | None = None
    session_started_at = time.monotonic()

    def release_slot() -> None:
        nonlocal session_handle
        if user_id is not None and session_handle is not None:
            voice_session_manager.release(user_id, session_handle)
            session_handle = None

    try:
        # 1. Require first-message authentication (never tokens in query strings)
        try:
            raw_auth = await asyncio.wait_for(
                websocket.receive_text(),
                timeout=VOICE_LIMITS.auth_timeout_seconds,
            )
            auth_msg = ClientAuthEvent.model_validate(json.loads(raw_auth))
        except (TimeoutError, json.JSONDecodeError, ValidationError):
            await _send_event(
                websocket,
                {
                    "event": "voice_error",
                    "code": "unauthorized",
                    "message": "Authentication required as the first WebSocket message.",
                },
            )
            await websocket.close(code=4401)
            return

        try:
            user_id, role = await _authenticate_ws_token(auth_msg.access_token, db)
        except DatabaseError as exc:
            err_code, err_message, close_code = _classify_auth_db_error(exc)
            logger.warning(
                "Voice WS auth/profile lookup failed [http_status=%s code=%s]",
                exc.status_code,
                err_code,
            )
            await _send_event(
                websocket,
                {
                    "event": "voice_error",
                    "code": err_code,
                    "message": err_message,
                },
            )
            await websocket.close(code=close_code)
            return
        except (PermissionError, ValueError):
            await _send_event(
                websocket,
                {
                    "event": "voice_error",
                    "code": "unauthorized",
                    "message": "Invalid or inactive user account.",
                },
            )
            await websocket.close(code=4401)
            return

        # 2. Enforce session concurrency & rate limits
        try:
            session_handle = voice_session_manager.acquire(user_id)
        except SessionLimitError as exc:
            user_id = None  # Did not acquire slot
            await _send_event(
                websocket,
                {"event": "voice_error", "code": exc.code, "message": exc.message},
            )
            await websocket.close(code=4429)
            return

        await _send_event(websocket, {"event": "authenticated", "role": role})
        logger.info("Voice WS authenticated [role=%s]", role)

        # 3. Verify backend Sarvam credentials exist before opening upstream socket
        try:
            sarvam_cfg = get_sarvam_config(settings)
        except ProviderNotConfiguredError as exc:
            await _send_event(
                websocket,
                {"event": "voice_error", "code": "service_unavailable", "message": str(exc)},
            )
            await websocket.close(code=1011)
            return

        await _send_event(
            websocket,
            {
                "event": "ready",
                "stt_model": sarvam_cfg.stt_model,
                "target_sample_rate": 16000,
                "chunk_ms": 100,
            },
        )

        # 4. Wait for start event configuring language/mode
        try:
            raw_start = await asyncio.wait_for(
                websocket.receive_text(),
                timeout=VOICE_LIMITS.idle_timeout_seconds,
            )
            start_msg = ClientStartEvent.model_validate(json.loads(raw_start))
        except (TimeoutError, json.JSONDecodeError, ValidationError):
            await _send_event(
                websocket,
                {
                    "event": "voice_error",
                    "code": "invalid_start",
                    "message": "Expected a valid 'start' configuration event.",
                },
            )
            await websocket.close(code=1003)
            return

        stt_stream = stt_factory(
            api_key=sarvam_cfg.api_key,
            language_code=start_msg.language_code,
            model=sarvam_cfg.stt_model,
            stream_type=start_msg.stream_type or sarvam_cfg.stt_stream_type,
            mode=start_msg.mode or sarvam_cfg.stt_mode,
            sample_rate=start_msg.sample_rate,
        )

        try:
            await stt_stream.connect()
        except SarvamSttError as exc:
            await _send_event(
                websocket,
                {"event": "voice_error", "code": exc.code, "message": exc.message},
            )
            await websocket.close(code=1011)
            return

        await _send_event(
            websocket,
            {
                "event": "session_started",
                "language_code": start_msg.language_code,
                "model": sarvam_cfg.stt_model,
            },
        )
        logger.info(
            "Voice WS Sarvam session started [lang=%s model=%s sample_rate=%s]",
            start_msg.language_code,
            sarvam_cfg.stt_model,
            start_msg.sample_rate,
        )

        session_started_at = time.monotonic()
        stop_event = asyncio.Event()
        client_requested_stop = asyncio.Event()

        async def forward_client_to_sarvam() -> None:
            while not stop_event.is_set():
                elapsed = time.monotonic() - session_started_at
                if elapsed >= VOICE_LIMITS.max_session_seconds:
                    await _send_event(
                        websocket,
                        {
                            "event": "voice_error",
                            "code": "max_duration_reached",
                            "message": "Maximum voice session duration reached.",
                        },
                    )
                    stop_event.set()
                    break

                try:
                    raw = await asyncio.wait_for(
                        websocket.receive_text(),
                        timeout=VOICE_LIMITS.idle_timeout_seconds,
                    )
                except TimeoutError:
                    await _send_event(
                        websocket,
                        {
                            "event": "voice_error",
                            "code": "idle_timeout",
                            "message": "Voice session closed due to inactivity.",
                        },
                    )
                    stop_event.set()
                    break

                try:
                    msg = json.loads(raw)
                except json.JSONDecodeError:
                    await _send_event(
                        websocket,
                        {
                            "event": "voice_error",
                            "code": "invalid_message",
                            "message": "Malformed JSON message.",
                        },
                    )
                    continue

                evt = msg.get("event") if isinstance(msg, dict) else None
                if evt == "ping":
                    await _send_event(websocket, {"event": "pong"})
                elif evt == "stop":
                    client_requested_stop.set()
                    await stt_stream.flush_and_end()
                    break
                elif evt == "audio":
                    try:
                        audio_evt = ClientAudioEvent.model_validate(msg)
                        pcm_bytes = decode_base64_pcm(audio_evt.audio)
                    except (ValidationError, AudioFormatError) as exc:
                        await _send_event(
                            websocket,
                            {
                                "event": "voice_error",
                                "code": "invalid_audio",
                                "message": str(exc),
                            },
                        )
                        continue
                    await stt_stream.send_pcm_chunk(pcm_bytes)

        async def forward_sarvam_to_client() -> None:
            while not stop_event.is_set():
                events = await stt_stream.receive_events()
                for event in events:
                    evt_name = event.get("event")
                    # We already sent session_started after stt_stream.connect(); avoid
                    # re-emitting it or the browser initializes AudioWorklet twice.
                    if evt_name == "session_started":
                        continue
                    if evt_name == "session_completed":
                        stop_event.set()
                        return
                    await _send_event(websocket, event)

        client_task = asyncio.create_task(forward_client_to_sarvam())
        provider_task = asyncio.create_task(forward_sarvam_to_client())

        done, pending = await asyncio.wait(
            {client_task, provider_task},
            return_when=asyncio.FIRST_COMPLETED,
        )

        # After client sends "stop", drain remaining Sarvam final transcripts before closing.
        if (
            client_task in done
            and provider_task in pending
            and client_requested_stop.is_set()
            and not stop_event.is_set()
        ):
            try:
                await asyncio.wait_for(provider_task, timeout=3.5)
            except TimeoutError:
                provider_task.cancel()
                await asyncio.gather(provider_task, return_exceptions=True)
            except Exception as exc:
                if isinstance(exc, SarvamSttError):
                    await _send_event(
                        websocket,
                        {"event": "voice_error", "code": exc.code, "message": exc.message},
                    )
                elif not isinstance(exc, WebSocketDisconnect):
                    logger.warning("Voice provider drain ended with %s", exc.__class__.__name__)
            pending = set()

        for task in pending:
            task.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)

        for task in done:
            exc = task.exception()
            if isinstance(exc, SarvamSttError):
                await _send_event(
                    websocket,
                    {"event": "voice_error", "code": exc.code, "message": exc.message},
                )
            elif isinstance(exc, WebSocketDisconnect):
                pass
            elif exc is not None:
                logger.warning("Voice proxy task ended with %s", exc.__class__.__name__)

        # Release concurrency slot BEFORE notifying client so rapid back-to-back
        # voice sessions never hit a false `session_limit_reached` race.
        release_slot()

        duration_s = max(0, int(round(time.monotonic() - session_started_at)))
        with contextlib.suppress(Exception):
            await _send_event(
                websocket,
                {"event": "session_completed", "duration_seconds": duration_s},
            )

    except WebSocketDisconnect:
        logger.info("Client disconnected from voice stream.")
    finally:
        release_slot()
        if stt_stream is not None:
            await stt_stream.close()
