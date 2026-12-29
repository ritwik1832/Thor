"""Async REST client for Sarvam AI Text-to-Speech (Bulbul v4 Flash).

Official endpoint: POST https://api.sarvam.ai/text-to-speech
Auth header:       api-subscription-key: <backend-only key>
Never guesses speaker identifiers; validates persona format for bulbul:v4-flash.
"""

from __future__ import annotations

import base64
import binascii
import logging
import re

import httpx

from app.voice.config import (
    MAX_TTS_TEXT_LENGTH,
    SARVAM_TTS_REST_URL,
    SUPPORTED_TTS_LANGUAGES,
)

logger = logging.getLogger("prajavoice.voice.tts")

# Official Bulbul v4 Flash speakers follow <name>_<lang>_<style> (never bare v3 names).
_V4_SPEAKER_RE = re.compile(r"^[a-z0-9]+_[a-z0-9]+_[a-z0-9_]+$")


class SarvamTtsError(RuntimeError):
    """Typed TTS error mapped cleanly to HTTP status codes."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def validate_v4_speaker(speaker: str | None, model: str, language_code: str) -> str:
    """Ensure a speaker ID is explicitly configured and compatible with model & language."""
    if not speaker or not speaker.strip():
        raise SarvamTtsError(
            status_code=503,
            code="speaker_not_configured",
            message=(
                f"TTS speaker for {language_code} is not configured. "
                "Set SARVAM_TTS_TELUGU_SPEAKER / SARVAM_TTS_ENGLISH_SPEAKER in apps/api/.env."
            ),
        )
    cleaned = speaker.strip().lower()
    if model == "bulbul:v4-flash" and not _V4_SPEAKER_RE.match(cleaned):
        raise SarvamTtsError(
            status_code=400,
            code="invalid_speaker",
            message=(
                f"Speaker '{speaker}' is not a valid bulbul:v4-flash persona ID "
                "(expected <name>_<language>_<style>). Legacy v3 bare names are unsupported."
            ),
        )
    return cleaned


class SarvamTtsClient:
    """Async client calling Sarvam AI /text-to-speech REST API."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "bulbul:v4-flash",
        transport: httpx.AsyncBaseTransport | None = None,
        timeout_seconds: float = 20.0,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._transport = transport
        self._timeout = timeout_seconds

    async def synthesize(
        self,
        *,
        text: str,
        language_code: str,
        speaker: str | None,
        pace: float = 1.0,
        speech_sample_rate: int = 22050,
    ) -> tuple[bytes, str]:
        """Return raw decoded WAV audio bytes and MIME type (`audio/wav`)."""
        cleaned_text = text.strip()
        if not cleaned_text or len(cleaned_text) > MAX_TTS_TEXT_LENGTH:
            raise SarvamTtsError(
                status_code=422,
                code="invalid_text_length",
                message=f"TTS text must be between 1 and {MAX_TTS_TEXT_LENGTH} characters.",
            )
        if language_code not in SUPPORTED_TTS_LANGUAGES:
            raise SarvamTtsError(
                status_code=400,
                code="unsupported_language",
                message=f"Unsupported TTS language: {language_code}.",
            )
        if not (0.5 <= pace <= 2.0):
            raise SarvamTtsError(
                status_code=422,
                code="invalid_pace",
                message="TTS pace must be between 0.5 and 2.0.",
            )

        valid_speaker = validate_v4_speaker(speaker, self._model, language_code)

        payload = {
            "text": cleaned_text,
            "language_code": language_code,
            "model": self._model,
            "speaker": valid_speaker,
            "pace": pace,
            "speech_sample_rate": speech_sample_rate,
        }

        try:
            async with httpx.AsyncClient(
                timeout=self._timeout,
                transport=self._transport,
            ) as client:
                response = await client.post(
                    SARVAM_TTS_REST_URL,
                    headers={
                        "api-subscription-key": self._api_key,
                        "Content-Type": "application/json",
                        "Accept": "application/json",
                    },
                    json=payload,
                )
        except httpx.HTTPError as exc:
            logger.warning("Sarvam TTS HTTP error: %s", exc.__class__.__name__)
            raise SarvamTtsError(
                status_code=503,
                code="provider_unavailable",
                message="Text-to-speech service is temporarily unreachable.",
            ) from exc

        if response.status_code in (401, 403):
            raise SarvamTtsError(
                status_code=502,
                code="invalid_api_key",
                message="Voice provider authentication failed. Check SARVAM_API_KEY.",
            )
        if response.status_code == 429:
            raise SarvamTtsError(
                status_code=429,
                code="quota_unavailable",
                message="Voice synthesis quota exceeded. Please try again later.",
            )
        if response.status_code in (400, 422):
            detail = "Invalid TTS parameters or speaker ID."
            try:
                body = response.json()
                err_msg = body.get("error", {})
                if isinstance(err_msg, dict) and err_msg.get("message"):
                    detail = str(err_msg["message"])
                elif body.get("message"):
                    detail = str(body["message"])
            except Exception:
                pass
            raise SarvamTtsError(status_code=400, code="provider_validation_error", message=detail)
        if response.status_code >= 400:
            raise SarvamTtsError(
                status_code=502,
                code="provider_error",
                message=f"Voice synthesis failed (HTTP {response.status_code}).",
            )

        body = response.json()
        audios = body.get("audios") if isinstance(body, dict) else None
        if not isinstance(audios, list) or not audios or not isinstance(audios[0], str):
            raise SarvamTtsError(
                status_code=502,
                code="empty_audio",
                message="Voice synthesis returned no audio data.",
            )

        try:
            audio_bytes = base64.b64decode(audios[0], validate=True)
        except (binascii.Error, ValueError) as exc:
            raise SarvamTtsError(
                status_code=502,
                code="corrupt_audio",
                message="Voice synthesis returned malformed audio data.",
            ) from exc

        return audio_bytes, "audio/wav"
