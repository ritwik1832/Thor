"""Agent 5: Public Health Risk Intelligence Agent — environmental risk signals only.

SAFETY INVARIANTS:
- NEVER diagnoses diseases.
- NEVER declares outbreaks.
- ALWAYS sets `human_review_required = True`.
"""

from __future__ import annotations

from app.agents.schemas import ExtractedIssue, HealthRiskOutput, HealthRiskSignal

_HEALTH_CATEGORIES = frozenset(
    {"stagnant_water", "sewage", "drainage", "sanitation", "public_health"}
)
_SENSITIVE_LOCATIONS = ("school", "hospital", "clinic", "anganwadi", "పాఠశాల", "ఆసుపత్రి")


def should_run_health_agent(issues: list[ExtractedIssue], transcript: str) -> bool:
    """Conditional edge predicate: invoke Agent 5 only when relevant signals exist."""
    if any(i.category in _HEALTH_CATEGORIES for i in issues):
        return True
    low = transcript.lower()
    return any(w in low for w in ("mosquito", "sewage", "stagnant", "దోమ", "నిల్వ నీరు", "మురుగు"))


def run_public_health_risk(
    *,
    issues: list[ExtractedIssue],
    transcript: str,
) -> HealthRiskOutput:
    """Assess environmental sanitation risk signals for official human review."""
    if not should_run_health_agent(issues, transcript):
        return HealthRiskOutput(triggered=False, signals=[], inspection_recommended=False)

    low = transcript.lower()
    near_sensitive = any(term in low for term in _SENSITIVE_LOCATIONS)
    signals: list[HealthRiskSignal] = []

    cats = {i.category for i in issues}
    if "stagnant_water" in cats or "drainage" in cats or "sewage" in cats:
        evidence = [c for c in ("stagnant_water", "drainage", "sewage") if c in cats]
        if near_sensitive:
            evidence.append("reported_near_sensitive_location")
        level = (
            "high"
            if ("sewage" in cats or "stagnant_water" in cats or near_sensitive)
            else "moderate"
        )
        signals.append(
            HealthRiskSignal(
                risk_category="sanitation" if "sewage" not in cats else "public_health",
                risk_level=level,
                evidence=evidence,
                explanation_en=(
                    "Reported drainage/sewage/stagnant-water conditions warrant human sanitation "
                    "inspection. This is an environmental risk signal, not a medical diagnosis."
                ),
                explanation_te=(
                    "నివేదించిన డ్రైనేజీ/మురుగు/నిల్వ నీటి పరిస్థితులకు అధికారి పారిశుధ్య తనిఖీ సిఫార్సు చేయబడింది. "
                    "ఇది పర్యావరణ ప్రమాద సంకేతం మాత్రమే — వైద్య నిర్ధారణ కాదు."
                ),
                confidence=0.72 if near_sensitive else 0.62,
            )
        )

    if "public_health" in cats or "sanitation" in cats:
        signals.append(
            HealthRiskSignal(
                risk_category="public_health",
                risk_level="moderate",
                evidence=sorted(cats & {"public_health", "sanitation"}),
                explanation_en=(
                    "Community sanitation/health inspection request logged for official review. "
                    "No outbreak is declared by automated analysis."
                ),
                explanation_te=(
                    "ప్రజారోగ్య తనిఖీ అభ్యర్థన అధికారి సమీక్ష కోసం నమోదు చేయబడింది. "
                    "ఆటోమేటెడ్ విశ్లేషణ ఎలాంటి వ్యాధి వ్యాప్తిని ప్రకటించదు."
                ),
                confidence=0.60,
            )
        )

    return HealthRiskOutput(
        triggered=True,
        signals=signals,
        inspection_recommended=bool(signals),
        is_medical_diagnosis=False,
        declares_outbreak=False,
        human_review_required=True,
    )
