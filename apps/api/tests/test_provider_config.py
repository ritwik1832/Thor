"""Tests for backend provider configuration guards and secret masking."""

import pytest

from app.core.config import Settings
from app.services.provider_config import (
    ProviderNotConfiguredError,
    get_gemini_config,
    get_sarvam_config,
)


def test_missing_gemini_and_sarvam_raise_clear_errors() -> None:
    empty = Settings(_env_file=None, gemini_api_key=None, sarvam_api_key=None)

    with pytest.raises(ProviderNotConfiguredError, match="GEMINI_API_KEY"):
        get_gemini_config(empty)

    with pytest.raises(ProviderNotConfiguredError, match="SARVAM_API_KEY"):
        get_sarvam_config(empty)


def test_configured_providers_load_models_without_leaking_secrets() -> None:
    settings = Settings(
        _env_file=None,
        gemini_api_key="dummy-gemini-secret-123",
        gemini_model="gemini-2.5-flash",
        sarvam_api_key="dummy-sarvam-secret-456",
        sarvam_stt_model="saaras:v4",
        sarvam_stt_stream_type="fast",
        sarvam_stt_mode="codemix",
        sarvam_tts_model="bulbul:v4-flash",
    )

    gemini_cfg = get_gemini_config(settings)
    sarvam_cfg = get_sarvam_config(settings)

    assert gemini_cfg.model == "gemini-2.5-flash"
    assert sarvam_cfg.stt_model == "saaras:v4"
    assert sarvam_cfg.stt_stream_type == "fast"
    assert sarvam_cfg.stt_mode == "codemix"
    assert sarvam_cfg.tts_model == "bulbul:v4-flash"
    assert settings.sarvam_stt_configured is True
    assert settings.sarvam_tts_configured is True
    assert "dummy-gemini-secret-123" not in repr(settings)
    assert "dummy-sarvam-secret-456" not in repr(settings)
