"""Uncertainty & uncalibrated model score helpers."""

from __future__ import annotations

from app.vision.schemas import LightingCondition, VisionCategory, VisionFinding


def compute_overall_model_score(findings: list[VisionFinding]) -> float | None:
    """Return mean estimated model score across observations (explicitly uncalibrated)."""
    if not findings:
        return None
    return round(sum(f.model_score for f in findings) / len(findings), 3)


def build_uncertainty_explanations(
    *,
    categories: list[VisionCategory],
    findings: list[VisionFinding],
    lighting_condition: LightingCondition,
    low_confidence_threshold: float = 0.60,
) -> list[str]:
    """Generate honest limitations & uncertainty disclosures for human reviewers."""
    notes: list[str] = []

    if not findings:
        notes.append(
            "No high-confidence visible infrastructure issues were detected in the photograph."
        )

    low_scores = [f.finding for f in findings if f.model_score < low_confidence_threshold]
    if low_scores:
        notes.append(
            f"Lower estimated model score on: {', '.join(low_scores)}. "
            "Field inspection is recommended to confirm."
        )

    if "streetlight" in categories and lighting_condition == "daylight":
        notes.append(
            "A photograph taken during daylight cannot reliably establish whether a "
            "streetlight operates at night."
        )

    if "drainage" in categories:
        notes.append(
            "A photograph alone cannot establish the exact subterranean cause of a "
            "drainage blockage."
        )

    if "sewage" in categories or "drinking_water" in categories:
        notes.append(
            "Visual evidence alone cannot confirm water contamination; "
            "laboratory or authorized inspection is required."
        )

    notes.append(
        "Displayed model scores are uncalibrated vision estimates, "
        "not scientifically calibrated probabilities."
    )
    return notes
