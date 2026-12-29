"""Safe backend-only credential accessors for AI and Voice integrations.

Raises understandable HTTP 503 errors when required secrets are missing,
and never includes secret values in error messages or logs.
"""

from dataclasses import dataclass

from app.core.config import Settings


class ProviderNotConfiguredError(RuntimeError):
    """Raised when a required backend integration credential is missing."""

    def __init__(self, provider: str, missing_vars: list[str]) -> None:
        self.provider = provider
        self.missing_vars = missing_vars
        vars_text = ", ".join(missing_vars)
        super().__init__(
            f"{provider} is not configured. Set {vars_text} in apps/api/.env."
        )


@dataclass(frozen=True)
class GeminiProviderConfig:
    """Validated Gemini configuration (API key never exposed in API responses)."""

    api_key: str
    model: str


@dataclass(frozen=True)
class SarvamProviderConfig:
    """Validated Sarvam AI configuration (API key never exposed in API responses)."""

    api_key: str
    default_language: str
    stt_model: str
    stt_stream_type: str
    stt_mode: str
    tts_model: str
    tts_telugu_speaker: str | None
    tts_english_speaker: str | None


def get_gemini_config(settings: Settings) -> GeminiProviderConfig:
    """Return validated Gemini backend credentials or raise a clear error."""
    if not settings.gemini_configured or not settings.gemini_api_key:
        raise ProviderNotConfiguredError("Google Gemini API", ["GEMINI_API_KEY"])
    return GeminiProviderConfig(
        api_key=settings.gemini_api_key.get_secret_value().strip(),
        model=settings.gemini_model,
    )


def get_sarvam_config(settings: Settings) -> SarvamProviderConfig:
    """Return validated Sarvam AI backend credentials or raise a clear error."""
    if not settings.sarvam_configured or not settings.sarvam_api_key:
        raise ProviderNotConfiguredError("Sarvam AI Voice", ["SARVAM_API_KEY"])
    return SarvamProviderConfig(
        api_key=settings.sarvam_api_key.get_secret_value().strip(),
        default_language=settings.sarvam_default_language,
        stt_model=settings.sarvam_stt_model,
        stt_stream_type=settings.sarvam_stt_stream_type,
        stt_mode=settings.sarvam_stt_mode,
        tts_model=settings.sarvam_tts_model,
        tts_telugu_speaker=settings.sarvam_tts_telugu_speaker or None,
        tts_english_speaker=settings.sarvam_tts_english_speaker or None,
    )
