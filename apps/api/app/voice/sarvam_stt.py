"""Async WebSocket client for Sarvam AI Realtime Streaming STT (Saaras v4).

Official endpoint: wss://api.sarvam.ai/speech-to-text-realtime/ws
Auth header:       Api-Subscription-Key: <backend-only key>
Audio input:       {"event": "audio_input", "audio": "<base64 pcm_s16le 16kHz mono>"}
"""

from __future__ import annotations

import base64
import contextlib
import json
import logging
from typing import Any
from urllib.parse import urlencode

import websockets
from websockets.exceptions import InvalidStatus, WebSocketException

from app.voice.audio_utils import validate_pcm16_chunk
from app.voice.config import (
    SARVAM_STT_WS_URL,
    SUPPORTED_STT_LANGUAGES,
    SUPPORTED_STT_MODES,
    SUPPORTED_STT_STREAM_TYPES,
    TARGET_SAMPLE_RATE,
)

logger = logging.getLogger("prajavoice.voice.stt")


class SarvamSttError(RuntimeError):
    """Typed provider error mapped to safe citizen-facing error codes."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def build_sarvam_stt_url(
    *,
    language_code: str = "auto",
    model: str = "saaras:v4",
    stream_type: str = "fast",
    mode: str = "codemix",
    sample_rate: int = TARGET_SAMPLE_RATE,
) -> str:
    """Build official Sarvam Saaras v4 Realtime WebSocket URL with validated params."""
    if language_code not in SUPPORTED_STT_LANGUAGES:
        raise SarvamSttError("unsupported_language", f"Unsupported language: {language_code}")
    if stream_type not in SUPPORTED_STT_STREAM_TYPES:
        raise SarvamSttError("invalid_config", f"Unsupported stream_type: {stream_type}")
    if mode not in SUPPORTED_STT_MODES:
        raise SarvamSttError("invalid_config", f"Unsupported mode: {mode}")

    query = urlencode(
        {
            "language_code": language_code,
            "model": model,
            "stream_type": stream_type,
            "mode": mode,
            "sample_rate": str(sample_rate),
            "input_audio_codec": "pcm_s16le",
        }
    )
    return f"{SARVAM_STT_WS_URL}?{query}"


def normalize_sarvam_event(raw: dict[str, Any]) -> list[dict[str, Any]]:
    """Map official Sarvam realtime events to PRAJAVOICE 360 WebSocket protocol events.

    Never fabricates transcripts; forwards real provider payloads accurately.
    """
    event_type = str(raw.get("event") or raw.get("type") or "").strip().lower()
    data = raw.get("data") if isinstance(raw.get("data"), dict) else raw
    output: list[dict[str, Any]] = []

    if event_type in ("session.begin", "session_started", "ready"):
        output.append(
            {
                "event": "session_started",
                "session_id": data.get("session_id") or raw.get("session_id"),
            }
        )
        return output

    if event_type in ("speech.start", "speech_start", "vad.start", "vad_start", "start_speech"):
        output.append({"event": "vad_speech_start"})
        return output

    if event_type in ("speech.end", "speech_end", "vad.end", "vad_end", "end_speech"):
        output.append({"event": "vad_speech_end"})
        return output

    if event_type in ("transcript.partial", "partial_transcript", "transcript_partial"):
        text = str(data.get("transcript") or data.get("text") or "")
        lang = data.get("language_code") or raw.get("language_code")
        if text:
            output.append(
                {
                    "event": "transcript_partial",
                    "text": text,
                    "language_code": lang,
                }
            )
        return output

    if event_type in ("transcript.final", "final_transcript", "transcript_final", "transcript"):
        text = str(data.get("transcript") or data.get("text") or "")
        lang = data.get("language_code") or raw.get("language_code")
        if lang:
            output.append({"event": "language_detected", "language_code": lang})
        if text:
            output.append(
                {
                    "event": "transcript_final",
                    "text": text,
                    "language_code": lang,
                }
            )
        return output

    if event_type in ("session.end", "session_completed", "done"):
        output.append({"event": "session_completed"})
        return output

    if event_type == "error":
        message = str(data.get("message") or raw.get("message") or "Voice provider error.")
        code = str(data.get("code") or "provider_error")
        output.append({"event": "voice_error", "code": code, "message": message})
        return output

    return output


class SarvamSttStream:
    """Managed async WebSocket connection to Sarvam Saaras v4 Realtime STT."""

    def __init__(
        self,
        *,
        api_key: str,
        language_code: str = "auto",
        model: str = "saaras:v4",
        stream_type: str = "fast",
        mode: str = "codemix",
        sample_rate: int = TARGET_SAMPLE_RATE,
        connector: Any = None,
    ) -> None:
        self._api_key = api_key
        self._url = build_sarvam_stt_url(
            language_code=language_code,
            model=model,
            stream_type=stream_type,
            mode=mode,
            sample_rate=sample_rate,
        )
        self._connector = connector or websockets.connect
        self._ws: Any = None

    async def connect(self) -> None:
        """Open authenticated WebSocket connection to Sarvam AI (backend-only key)."""
        try:
            self._ws = await self._connector(
                self._url,
                additional_headers={"Api-Subscription-Key": self._api_key},
                max_size=2 * 1024 * 1024,
                ping_interval=20,
                ping_timeout=20,
            )
        except InvalidStatus as exc:
            status_code = getattr(exc.response, "status_code", None)
            if status_code in (401, 403):
                raise SarvamSttError(
                    "invalid_api_key",
                    "Voice provider authentication failed. Check SARVAM_API_KEY.",
                ) from exc
            if status_code == 429:
                raise SarvamSttError(
                    "quota_unavailable",
                    "Voice service quota is temporarily unavailable. Please try again later.",
                ) from exc
            raise SarvamSttError(
                "provider_connection_error",
                f"Voice provider rejected connection (HTTP {status_code}).",
            ) from exc
        except (OSError, TimeoutError, WebSocketException) as exc:
            logger.warning("Sarvam STT WebSocket connect failed: %s", exc.__class__.__name__)
            raise SarvamSttError(
                "provider_connection_error",
                "Could not connect to the voice recognition service.",
            ) from exc

    async def send_pcm_chunk(self, pcm_bytes: bytes) -> None:
        """Validate and send a mono PCM16 chunk as Sarvam `audio_input` JSON frame."""
        if self._ws is None:
            raise SarvamSttError("provider_disconnected", "Voice stream is not connected.")
        validate_pcm16_chunk(pcm_bytes)
        payload = {
            "event": "audio_input",
            "audio": base64.b64encode(pcm_bytes).decode("ascii"),
        }
        try:
            await self._ws.send(json.dumps(payload))
        except WebSocketException as exc:
            raise SarvamSttError(
                "provider_disconnected",
                "Voice recognition connection closed unexpectedly.",
            ) from exc

    async def flush_and_end(self) -> None:
        """Flush buffered audio and signal graceful end of utterance to Sarvam."""
        if self._ws is None:
            return
        try:
            await self._ws.send(json.dumps({"event": "flush"}))
            await self._ws.send(json.dumps({"event": "end"}))
        except WebSocketException:
            pass

    async def receive_events(self) -> list[dict[str, Any]]:
        """Receive one upstream message and return normalized event dicts."""
        if self._ws is None:
            raise SarvamSttError("provider_disconnected", "Voice stream is not connected.")
        try:
            raw_msg = await self._ws.recv()
        except WebSocketException as exc:
            raise SarvamSttError(
                "provider_disconnected",
                "Voice recognition connection closed.",
            ) from exc

        if isinstance(raw_msg, bytes):
            return []
        try:
            parsed = json.loads(raw_msg)
        except json.JSONDecodeError:
            return []
        if not isinstance(parsed, dict):
            return []
        return normalize_sarvam_event(parsed)

    async def close(self) -> None:
        """Close upstream WebSocket safely."""
        if self._ws is not None:
            with contextlib.suppress(Exception):
                await self._ws.close()
            self._ws = None
