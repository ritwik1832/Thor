"""Voice runtime constants and Sarvam AI endpoint configuration."""

from dataclasses import dataclass

from app.core.config import Settings

SARVAM_STT_WS_URL = "wss://api.sarvam.ai/speech-to-text-realtime/ws"
SARVAM_TTS_REST_URL = "https://api.sarvam.ai/text-to-speech"

TARGET_SAMPLE_RATE = 16_000
DEFAULT_CHUNK_MS = 100
PCM16_BYTES_PER_SAMPLE = 2
EXPECTED_100MS_CHUNK_BYTES = TARGET_SAMPLE_RATE * PCM16_BYTES_PER_SAMPLE * DEFAULT_CHUNK_MS // 1000
MAX_AUDIO_CHUNK_BYTES = 128_000  # Official Sarvam realtime per-message audio cap
MAX_TTS_TEXT_LENGTH = 2_500  # Official Sarvam TTS character cap
SUPPORTED_STT_LANGUAGES = frozenset({"auto", "te-IN", "en-IN"})
SUPPORTED_TTS_LANGUAGES = frozenset({"te-IN", "en-IN"})
SUPPORTED_STT_MODES = frozenset({"transcribe", "translate", "verbatim", "translit", "codemix"})
SUPPORTED_STT_STREAM_TYPES = frozenset({"fast", "balanced"})


@dataclass(frozen=True)
class VoiceLimits:
    """Operational safety limits protecting sessions and provider quota."""

    max_session_seconds: int = 180
    idle_timeout_seconds: int = 30
    auth_timeout_seconds: int = 10
    max_concurrent_sessions_per_user: int = 2
    max_sessions_per_minute: int = 10
    max_audio_chunk_bytes: int = MAX_AUDIO_CHUNK_BYTES


VOICE_LIMITS = VoiceLimits()


def resolve_tts_speaker(settings: Settings, language_code: str, override: str | None) -> str | None:
    """Return configured speaker ID for the requested language, never guessing one."""
    if override and override.strip():
        return override.strip()
    if language_code == "te-IN":
        return (settings.sarvam_tts_telugu_speaker or "").strip() or None
    if language_code == "en-IN":
        return (settings.sarvam_tts_english_speaker or "").strip() or None
    return None
