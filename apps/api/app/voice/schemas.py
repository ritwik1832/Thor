"""Pydantic schemas for the Phase 4 WebSocket protocol, TTS, and confirmation endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.voice.config import MAX_TTS_TEXT_LENGTH

VoiceLanguage = Literal["auto", "te-IN", "en-IN"]
TtsLanguage = Literal["te-IN", "en-IN"]
SttMode = Literal["transcribe", "translate", "verbatim", "translit", "codemix"]
SttStreamType = Literal["fast", "balanced"]


class VoiceStatusResponse(BaseModel):
    """Safe public voice readiness summary (ZERO secret values exposed)."""

    stt_configured: bool
    tts_configured: bool
    stt_model: str
    stt_stream_type: str
    stt_mode: str
    tts_model: str
    telugu_speaker_configured: bool
    english_speaker_configured: bool
    target_sample_rate: int = 16_000
    chunk_ms: int = 100
    raw_audio_stored: bool = False


class VoiceSpeakRequest(BaseModel):
    """Text-to-speech synthesis request for Sarvam Bulbul v4 Flash."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=MAX_TTS_TEXT_LENGTH)
    language_code: TtsLanguage = "te-IN"
    speaker: str | None = Field(default=None, max_length=100)
    pace: float = Field(default=1.0, ge=0.5, le=2.0)
    speech_sample_rate: Literal[8000, 16000, 22050, 24000] = 22050


class VoiceConfirmationRequest(BaseModel):
    """Build a deterministic bilingual confirmation prompt (no fake AI claims)."""

    model_config = ConfigDict(extra="forbid")

    transcript: str = Field(min_length=1, max_length=8000)
    language_code: Literal["auto", "te-IN", "en-IN"] = "en-IN"


class VoiceConfirmationResponse(BaseModel):
    """Deterministic confirmation message for citizen review and TTS playback."""

    language_code: TtsLanguage
    confirmation_text: str
    transcript: str
    complaint_registered: bool = False
    ai_analysis_performed: bool = False


class VoiceSessionRecordRequest(BaseModel):
    """Consent-gated metadata record for a completed voice session (no raw audio)."""

    model_config = ConfigDict(extra="forbid")

    language: Literal["en", "te", "mixed"]
    duration_seconds: int = Field(ge=0, le=3600)
    transcript_consent_given: bool = False
    transcript_confirmed: bool = False
    transcript_text: str | None = Field(default=None, max_length=8000)


class VoiceSessionRecordResponse(BaseModel):
    """Persisted voice session metadata."""

    id: UUID
    session_code: str
    language: str
    duration_seconds: int | None = None
    transcript_consent_given: bool
    transcript_confirmed: bool
    raw_audio_retained: bool = False
    session_status: str
    created_at: datetime | None = None


class ClientAuthEvent(BaseModel):
    """First-message WebSocket authentication payload (avoids tokens in URL query)."""

    event: Literal["authenticate"]
    access_token: str = Field(min_length=10, max_length=4096)


class ClientStartEvent(BaseModel):
    """Session configuration payload sent after authentication."""

    event: Literal["start"]
    language_code: VoiceLanguage = "auto"
    mode: SttMode | None = None
    stream_type: SttStreamType | None = None
    sample_rate: Literal[16000] = 16000


class ClientAudioEvent(BaseModel):
    """Streaming audio chunk (base64-encoded mono signed 16-bit LE PCM at 16 kHz)."""

    event: Literal["audio"]
    audio: str = Field(min_length=4, max_length=200_000)
