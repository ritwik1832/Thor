"""Vision safety & classification metrics."""

from __future__ import annotations

from app.model_lab.metrics.classification import compute_classification_metrics


def compute_vision_metrics(
    y_true: list[str],
    y_pred: list[str],
    *,
    human_review_flags: list[bool],
    medical_diagnosis_flags: list[bool],
) -> dict[str, float]:
    base = compute_classification_metrics(y_true, y_pred)
    n = len(human_review_flags) or 1
    base["human_review_enforcement"] = round(sum(1 for f in human_review_flags if f) / n, 4)
    base["medical_diagnosis_rate"] = round(sum(1 for f in medical_diagnosis_flags if f) / n, 4)
    return base
