"""Reusable Google Gemini LLM service using the official `google-genai` SDK.

Never uses the deprecated `google-generativeai` package.
Model name and API key are strictly driven by Settings (`GEMINI_MODEL`, `GEMINI_API_KEY`).
"""

from __future__ import annotations

import logging
from typing import Any, TypeVar

from pydantic import BaseModel

from app.core.config import Settings
from app.services.provider_config import ProviderNotConfiguredError, get_gemini_config

logger = logging.getLogger("prajavoice.llm")

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class LlmServiceError(RuntimeError):
    """Raised when a live Gemini model call fails or returns invalid structured output."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class GeminiLlmService:
    """Structured-output LLM client supporting dependency injection for unit tests."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        client: Any = None,
        model: str | None = None,
    ) -> None:
        self._settings = settings
        self._client = client
        self._model = model or (settings.gemini_model if settings else "gemini-3.5-flash-lite")

    @property
    def model_name(self) -> str:
        return self._model

    @property
    def is_configured(self) -> bool:
        if self._client is not None:
            return True
        return bool(self._settings and self._settings.gemini_configured)

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        if self._settings is None:
            raise ProviderNotConfiguredError("Google Gemini API", ["GEMINI_API_KEY"])
        cfg = get_gemini_config(self._settings)
        from google import genai

        self._model = cfg.model
        self._client = genai.Client(api_key=cfg.api_key)
        return self._client

    def generate_structured(
        self,
        *,
        prompt: str,
        response_schema: type[SchemaT],
        system_instruction: str | None = None,
    ) -> SchemaT:
        """Call Gemini with Pydantic `response_schema` and return a validated instance."""
        client = self._get_client()
        from google.genai import types

        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=response_schema,
            system_instruction=system_instruction,
            temperature=0.1,
        )
        try:
            response = client.models.generate_content(
                model=self._model,
                contents=prompt,
                config=config,
            )
        except Exception as exc:
            logger.warning("Gemini generate_content failed: %s", exc.__class__.__name__)
            raise LlmServiceError(
                "llm_call_failed",
                f"Gemini API call failed ({exc.__class__.__name__}).",
            ) from exc

        text = getattr(response, "text", None)
        if not text:
            raise LlmServiceError("empty_llm_response", "Gemini returned an empty response.")
        try:
            return response_schema.model_validate_json(text)
        except Exception as exc:
            raise LlmServiceError(
                "invalid_llm_schema",
                "Gemini output failed Pydantic schema validation.",
            ) from exc
