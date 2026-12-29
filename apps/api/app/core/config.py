"""Environment-driven application configuration using Pydantic Settings."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve apps/api/.env reliably regardless of the current working directory.
_BACKEND_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Typed application settings loaded from environment variables or apps/api/.env."""

    model_config = SettingsConfigDict(
        env_file=_BACKEND_ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "PRAJAVOICE 360 API"
    app_env: Literal["development", "staging", "production", "test"] = "development"
    app_version: str = "0.2.0"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    cors_origins_raw: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000",
        alias="CORS_ORIGINS",
    )

    # Backend-only Supabase configuration (NEVER expose service role key to frontend)
    supabase_url: str | None = None
    supabase_publishable_key: str | None = None
    supabase_service_role_key: SecretStr | None = None
    supabase_db_url: SecretStr | None = None
    supabase_evidence_bucket: str = "complaint-evidence"
    supabase_timeout_seconds: float = Field(default=10.0, gt=0, le=60.0)
    max_evidence_size_bytes: int = Field(default=10_485_760, gt=0, le=52_428_800)

    # Backend-only Google Gemini configuration
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-2.5-flash"
    vision_model: str | None = None
    max_vision_image_bytes: int = Field(default=8_388_608, gt=0, le=20_971_520)
    max_vision_dimension: int = Field(default=4096, ge=256, le=8192)

    # Backend-only Sarvam AI voice configuration
    sarvam_api_key: SecretStr | None = None
    sarvam_default_language: str = "te-IN"
    sarvam_stt_model: str = "saaras:v4"
    sarvam_stt_stream_type: str = "fast"
    sarvam_stt_mode: str = "codemix"
    sarvam_tts_model: str = "bulbul:v4-flash"
    sarvam_tts_telugu_speaker: str | None = None
    sarvam_tts_english_speaker: str | None = None

    # Phase 10: THOR Model Lab & controlled fine-tuning safety gates (OFF by default)
    enable_fine_tuning: bool = False
    allow_paid_tuning_jobs: bool = False
    fine_tuning_provider: str | None = None
    fine_tuning_base_model: str | None = None
    training_dataset_uri: str | None = None
    validation_dataset_uri: str | None = None
    cloud_project_id: str | None = None
    cloud_region: str | None = None
    cloud_storage_bucket: str | None = None

    @property
    def cors_origins(self) -> list[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins_raw.split(",") if origin.strip()]

    @staticmethod
    def _is_set(secret: SecretStr | None) -> bool:
        return bool(secret and secret.get_secret_value().strip())

    @staticmethod
    def _is_text_set(value: str | None) -> bool:
        return bool(value and value.strip())

    @property
    def gemini_configured(self) -> bool:
        return self._is_set(self.gemini_api_key)

    @property
    def effective_vision_model(self) -> str | None:
        if self._is_text_set(self.vision_model):
            return self.vision_model.strip()  # type: ignore[union-attr]
        if self._is_text_set(self.gemini_model):
            return self.gemini_model.strip()
        return None

    @property
    def sarvam_configured(self) -> bool:
        return self._is_set(self.sarvam_api_key)

    @property
    def sarvam_stt_configured(self) -> bool:
        return self.sarvam_configured and self._is_text_set(self.sarvam_stt_model)

    @property
    def sarvam_tts_configured(self) -> bool:
        return self.sarvam_configured and self._is_text_set(self.sarvam_tts_model)

    @property
    def supabase_configured(self) -> bool:
        return self._is_text_set(self.supabase_url) and self._is_set(
            self.supabase_service_role_key
        )

    @property
    def supabase_auth_configured(self) -> bool:
        return self._is_text_set(self.supabase_url) and (
            self._is_text_set(self.supabase_publishable_key)
            or self._is_set(self.supabase_service_role_key)
        )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
