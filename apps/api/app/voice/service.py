"""Voice service helpers: deterministic bilingual confirmations and privacy-safe metadata."""

from __future__ import annotations

import re

from app.core.config import Settings
from app.voice.config import DEFAULT_CHUNK_MS, TARGET_SAMPLE_RATE
from app.voice.schemas import (
    TtsLanguage,
    VoiceConfirmationResponse,
    VoiceStatusResponse,
)

_TELUGU_CHAR_RE = re.compile(r"[\u0C00-\u0C7F]")


def build_voice_status(settings: Settings) -> VoiceStatusResponse:
    """Return non-secret voice readiness flags for the frontend UI."""
    return VoiceStatusResponse(
        stt_configured=settings.sarvam_stt_configured,
        tts_configured=settings.sarvam_tts_configured,
        stt_model=settings.sarvam_stt_model,
        stt_stream_type=settings.sarvam_stt_stream_type,
        stt_mode=settings.sarvam_stt_mode,
        tts_model=settings.sarvam_tts_model,
        telugu_speaker_configured=bool((settings.sarvam_tts_telugu_speaker or "").strip()),
        english_speaker_configured=bool((settings.sarvam_tts_english_speaker or "").strip()),
        target_sample_rate=TARGET_SAMPLE_RATE,
        chunk_ms=DEFAULT_CHUNK_MS,
        raw_audio_stored=False,
    )


def resolve_confirmation_language(transcript: str, requested: str) -> TtsLanguage:
    """Choose Telugu or English confirmation prompt based on explicit selection or script."""
    if requested == "te-IN":
        return "te-IN"
    if requested == "en-IN":
        return "en-IN"
    return "te-IN" if _TELUGU_CHAR_RE.search(transcript) else "en-IN"


def build_confirmation_prompt(transcript: str, language_code: str) -> VoiceConfirmationResponse:
    """Generate a deterministic confirmation prompt without claiming AI analysis or registration."""
    cleaned = transcript.strip()
    resolved_lang = resolve_confirmation_language(cleaned, language_code)

    if resolved_lang == "te-IN":
        prompt = (
            f"మీ ఫిర్యాదును నేను ఇలా విన్నాను: {cleaned}. "
            "ఇది సరిగ్గా ఉందా? దయచేసి నిర్ధారించండి లేదా మార్పులు చేయండి."
        )
    else:
        prompt = (
            f"I understood your complaint. Here is what I heard: {cleaned}. "
            "Is this correct? Please confirm or edit before continuing."
        )

    return VoiceConfirmationResponse(
        language_code=resolved_lang,
        confirmation_text=prompt,
        transcript=cleaned,
        complaint_registered=False,
        ai_analysis_performed=False,
    )
