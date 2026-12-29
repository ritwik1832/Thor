"""Agent 2: Issue Understanding Agent — extracts multiple independent issues per complaint."""

from __future__ import annotations

import re

from pydantic import BaseModel, Field

from app.agents.schemas import ExtractedIssue, IssueExtractionOutput, SeverityLevel
from app.services.llm_service import GeminiLlmService, LlmServiceError
from app.services.provider_config import ProviderNotConfiguredError

_CATEGORY_RULES: list[tuple[str, str, tuple[str, ...], SeverityLevel]] = [
    (
        "drainage",
        "Blocked or overflowing drainage",
        ("drainage", "drain", "డ్రైనేజీ", "డ్రైనేజ్", "మురుగు కాలువ"),
        "high",
    ),
    (
        "sewage",
        "Sewage overflow or pipeline leak",
        ("sewage", "manhole", "మురుగునీరు", "మ్యాన్‌హోల్"),
        "high",
    ),
    ("garbage", "Garbage collection not completed", ("garbage", "waste", "trash", "చెత్త"), "medium"),
    (
        "streetlight",
        "Streetlights not functioning",
        ("streetlight", "street light", "lamp", "వీధి దీప", "లైట్"),
        "medium",
    ),
    (
        "road_damage",
        "Road damage or potholes",
        ("road damage", "damaged road", "broken road", "road repair", "pothole", "రోడ్డు పాడ", "గుంత"),
        "medium",
    ),
    (
        "drinking_water",
        "Drinking water supply issue",
        ("drinking water", "water supply", "pipeline leak", "తాగునీరు"),
        "high",
    ),
    (
        "stagnant_water",
        "Stagnant water hazard",
        (
            "stagnant",
            "waterlogging",
            "mosquito",
            "నిల్వ నీరు",
            "నిల్వ ఉన్న నీరు",
            "నీరు నిలిచి",
            "నీళ్లు నిలిచి",
            "నీళ్ళు నిలిచి",
            "దోమ",
        ),
        "high",
    ),
    (
        "sanitation",
        "Sanitation or hygiene concern",
        ("sanitation", "toilet", "hygiene", "పారిశుధ్యం"),
        "medium",
    ),
    (
        "public_health",
        "Public health inspection request",
        ("health inspection", "fever", "outbreak", "ప్రజారోగ్య", "ఆరోగ్య తనిఖీ"),
        "high",
    ),
]

_DURATION_RE = re.compile(
    r"(\b(?:for\s+)?(?:\d+|one|two|three|four|five|six|seven)\s+(?:day|days|week|weeks|month|months|hour|hours)\b|(?:మూడు|రెండు|నాలుగు|\d+)\s*(?:రోజులుగా|వారాలుగా|నెలలుగా))",
    re.IGNORECASE,
)

_LOCATION_RE = re.compile(
    r"\b(?:near|at|in|opposite)\s+(?:the\s+)?([A-Za-z0-9\s]{3,35}?)(?=[,.]|and\b|is\b|are\b|has\b|have\b|$)",
    re.IGNORECASE,
)


class _GeminiIssuesEnvelope(BaseModel):
    issues: list[ExtractedIssue] = Field(default_factory=list)
    reported_duration: str | None = None
    reported_location: str | None = None


def _rule_extract_issues(transcript: str) -> IssueExtractionOutput:
    lowered = transcript.lower()
    dur_match = _DURATION_RE.search(transcript)
    duration = dur_match.group(1).strip() if dur_match else None
    loc_match = _LOCATION_RE.search(transcript)
    location = loc_match.group(1).strip() if loc_match else None

    issues: list[ExtractedIssue] = []
    for category, default_desc, keywords, severity in _CATEGORY_RULES:
        if any(kw in lowered for kw in keywords):
            issues.append(
                ExtractedIssue(
                    category=category,
                    description=default_desc,
                    duration_mentioned=duration,
                    location_mentioned=location,
                    severity_indicator=severity,
                )
            )

    if not issues:
        issues.append(
            ExtractedIssue(
                category="general_civic",
                description=transcript.strip()[:240],
                duration_mentioned=duration,
                location_mentioned=location,
                severity_indicator="medium",
            )
        )

    return IssueExtractionOutput(
        original_statement=transcript.strip(),
        issues=issues,
        reported_duration=duration,
        reported_location=location,
        analysis_source="deterministic_rules",
    )


def run_issue_understanding(
    transcript: str,
    *,
    llm_service: GeminiLlmService | None = None,
) -> IssueExtractionOutput:
    """Extract independent structured issues from Telugu/English/mixed transcripts.

    Uses Gemini structured output when `llm_service` is configured; otherwise falls back
    transparently to deterministic extraction (`analysis_source="deterministic_rules"`).
    Never invents missing facts.
    """
    cleaned = transcript.strip()
    if llm_service is not None and llm_service.is_configured:
        prompt = (
            "Extract all distinct civic or public-health issues from this citizen statement. "
            "Preserve facts accurately. Do NOT invent locations, dates, or diagnoses. "
            "Allowed category slugs: drainage, sewage, garbage, streetlight, road_damage, "
            "drinking_water, stagnant_water, sanitation, public_health, general_civic.\n\n"
            f"Citizen statement:\n{cleaned}"
        )
        try:
            parsed = llm_service.generate_structured(
                prompt=prompt,
                response_schema=_GeminiIssuesEnvelope,
                system_instruction="You are a multilingual Telugu/English civic issue extractor.",
            )
            if parsed.issues:
                return IssueExtractionOutput(
                    original_statement=cleaned,
                    issues=parsed.issues,
                    reported_duration=parsed.reported_duration,
                    reported_location=parsed.reported_location,
                    analysis_source="gemini",
                )
        except (ProviderNotConfiguredError, LlmServiceError):
            pass

    return _rule_extract_issues(cleaned)
