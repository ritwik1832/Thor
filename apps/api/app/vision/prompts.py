"""Uncertainty-aware system and user prompts for Gemini multimodal vision."""

from __future__ import annotations

VISION_SYSTEM_INSTRUCTION = """You are the THOR Vision Intelligence Agent for PRAJAVOICE 360.
Analyze the citizen-submitted civic infrastructure photograph honestly and conservatively.

STRICT SAFETY & EVIDENCE RULES:
1. Only describe conditions directly visible in the photograph. Never invent hidden causes.
2. Supported categories ONLY: garbage, drainage, sewage, drinking_water, road_damage, streetlight.
3. For streetlights photographed in daylight, explicitly state in `limitations` that a daylight
   photograph cannot establish whether the lamp operates at night.
4. Never claim that water is chemically or biologically contaminated from a photograph alone.
5. Never diagnose human diseases or declare disease outbreaks.
6. Always include realistic `limitations` explaining what the photograph cannot prove.
7. Set `inspection_recommended = true` whenever obstruction, sewage-like water, damage,
   or ambiguous evidence is visible.
8. Return raw model scores in [0, 1] as conservative estimates (NOT calibrated probabilities).
"""


def build_vision_user_prompt(
    *,
    citizen_statement: str | None = None,
    reported_categories: list[str] | None = None,
    lighting_hint: str = "unknown",
) -> str:
    """Build a concise grounded prompt referencing optional citizen context."""
    parts = [
        "Inspect this optional photograph for visible civic infrastructure issues.",
        f"Lighting condition hint: {lighting_hint}.",
    ]
    if reported_categories:
        parts.append(
            "Citizen-reported categories (for relevance comparison only — verify visually): "
            + ", ".join(reported_categories)
        )
    if citizen_statement:
        trimmed = citizen_statement.strip()[:600]
        parts.append(f"Citizen spoken/text context: {trimmed}")
    parts.append(
        "Return structured JSON matching the schema with visible observations and limitations."
    )
    return "\n".join(parts)
