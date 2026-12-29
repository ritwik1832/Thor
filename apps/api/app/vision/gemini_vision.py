"""Official `google-genai` multimodal vision provider (never fakes detections)."""

from __future__ import annotations

import logging
from typing import Any

from app.core.config import Settings
from app.vision.prompts import VISION_SYSTEM_INSTRUCTION, build_vision_user_prompt
from app.vision.schemas import GeminiVisionRawOutput, LightingCondition

logger = logging.getLogger("prajavoice.vision")


class VisionNotConfiguredError(RuntimeError):
    """Raised when GEMINI_API_KEY or VISION_MODEL is missing for live vision calls."""


class VisionProviderError(RuntimeError):
    """Raised when a live Gemini multimodal call fails or returns invalid JSON."""


class GeminiVisionProvider:
    """Multimodal Gemini client using `google-genai` `types.Part.from_bytes`."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        client: Any = None,
        model: str | None = None,
    ) -> None:
        self._settings = settings
        self._client = client
        self._model = model or (settings.effective_vision_model if settings else None)

    @property
    def is_configured(self) -> bool:
        if self._client is not None:
            return bool(self._model)
        return bool(
            self._settings
            and self._settings.gemini_configured
            and self._settings.effective_vision_model
        )

    @property
    def model_name(self) -> str:
        return self._model or ""

    def _get_client(self) -> Any:
        if self._client is not None:
            if not self._model:
                raise VisionNotConfiguredError("VISION_MODEL is not configured.")
            return self._client
        if not self._settings or not self._settings.gemini_configured:
            raise VisionNotConfiguredError(
                "Gemini Vision API is not configured (missing GEMINI_API_KEY)."
            )
        model = self._settings.effective_vision_model
        if not model:
            raise VisionNotConfiguredError(
                "Vision model is not configured (set VISION_MODEL or GEMINI_MODEL)."
            )
        from google import genai

        self._model = model
        api_key = self._settings.gemini_api_key.get_secret_value().strip()  # type: ignore[union-attr]
        self._client = genai.Client(api_key=api_key)
        return self._client

    def analyze_image(
        self,
        *,
        image_bytes: bytes,
        mime_type: str,
        citizen_statement: str | None = None,
        reported_categories: list[str] | None = None,
        lighting_hint: LightingCondition = "unknown",
    ) -> tuple[GeminiVisionRawOutput, str]:
        """Call Gemini multimodal API with sanitized image bytes and structured schema."""
        client = self._get_client()
        from google.genai import types

        prompt = build_vision_user_prompt(
            citizen_statement=citizen_statement,
            reported_categories=reported_categories,
            lighting_hint=lighting_hint,
        )
        contents = [
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            prompt,
        ]
        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=GeminiVisionRawOutput,
            system_instruction=VISION_SYSTEM_INSTRUCTION,
            temperature=0.1,
        )
        try:
            response = client.models.generate_content(
                model=self._model,
                contents=contents,
                config=config,
            )
        except Exception as exc:
            logger.warning("Gemini vision call failed: %s", exc.__class__.__name__)
            raise VisionProviderError(
                f"Vision analysis provider failed ({exc.__class__.__name__})."
            ) from exc

        raw_text = getattr(response, "text", None)
        if not raw_text:
            raise VisionProviderError("Vision provider returned an empty response.")
        try:
            parsed = GeminiVisionRawOutput.model_validate_json(raw_text)
        except Exception as exc:
            logger.warning("Gemini vision JSON validation failed: %s", exc.__class__.__name__)
            raise VisionProviderError(
                "Vision provider returned invalid structured output."
            ) from exc
        return parsed, self._model or ""
