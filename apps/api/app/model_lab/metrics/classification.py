"""Classification metrics: accuracy, precision, recall, macro-F1."""

from __future__ import annotations


def compute_classification_metrics(
    y_true: list[str],
    y_pred: list[str],
) -> dict[str, float]:
    if not y_true or len(y_true) != len(y_pred):
        return {"accuracy": 0.0, "macro_precision": 0.0, "macro_recall": 0.0, "macro_f1": 0.0}
    labels = sorted(set(y_true) | set(y_pred))
    correct = sum(1 for a, b in zip(y_true, y_pred, strict=True) if a == b)
    precisions: list[float] = []
    recalls: list[float] = []
    f1s: list[float] = []
    for lbl in labels:
        tp = sum(1 for a, b in zip(y_true, y_pred, strict=True) if a == lbl and b == lbl)
        fp = sum(1 for a, b in zip(y_true, y_pred, strict=True) if a != lbl and b == lbl)
        fn = sum(1 for a, b in zip(y_true, y_pred, strict=True) if a == lbl and b != lbl)
        p = tp / (tp + fp) if (tp + fp) else 0.0
        r = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) else 0.0
        precisions.append(p)
        recalls.append(r)
        f1s.append(f1)
    n = len(labels) or 1
    return {
        "accuracy": round(correct / len(y_true), 4),
        "macro_precision": round(sum(precisions) / n, 4),
        "macro_recall": round(sum(recalls) / n, 4),
        "macro_f1": round(sum(f1s) / n, 4),
    }
