"""Cross-modal evidence analysis connecting vision findings to Agent 5 health signals."""

from __future__ import annotations

from app.agents.public_health_risk import run_public_health_risk
from app.agents.schemas import ExtractedIssue
from app.vision.schemas import EnvironmentalVisualSignal, VisionCategory, VisionFinding


def derive_environmental_signals(
    *,
    detected_categories: list[VisionCategory],
    observations: list[VisionFinding],
    citizen_statement: str | None = None,
) -> list[EnvironmentalVisualSignal]:
    """Invoke Agent 5 safety rules on visual findings (never diagnoses or declares outbreaks)."""
    issues = [
        ExtractedIssue(
            category=cat,
            description=f"Visual assessment observed category '{cat}'",
            severity_indicator="high" if cat in ("sewage", "drainage") else "medium",
        )
        for cat in detected_categories
    ]
    obs_text = " ".join(f"{o.finding} {o.description}" for o in observations)
    combined_text = f"{citizen_statement or ''} {obs_text}".strip()
    health_out = run_public_health_risk(issues=issues, transcript=combined_text)
    if not health_out.triggered:
        return []

    return [
        EnvironmentalVisualSignal(
            risk_category=s.risk_category,
            risk_level=s.risk_level,
            evidence=s.evidence,
            explanation_en=s.explanation_en,
            explanation_te=s.explanation_te,
            is_medical_diagnosis=False,
            declares_outbreak=False,
            human_review_required=True,
        )
        for s in health_out.signals
    ]


def match_relevant_reported_issues(
    *,
    detected_categories: list[VisionCategory],
    reported_categories: list[str] | None,
) -> list[str]:
    """Identify which citizen-reported categories have supporting visual evidence."""
    if not reported_categories:
        return []
    detected_set = set(detected_categories)
    return sorted({cat for cat in reported_categories if cat in detected_set})
