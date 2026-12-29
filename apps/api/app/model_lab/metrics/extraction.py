"""Multi-issue structured extraction metrics (set precision/recall/F1 + exact match)."""

from __future__ import annotations


def compute_multilabel_extraction_metrics(
    expected_sets: list[set[str]],
    predicted_sets: list[set[str]],
) -> dict[str, float]:
    if not expected_sets or len(expected_sets) != len(predicted_sets):
        return {"exact_match": 0.0, "precision": 0.0, "recall": 0.0, "macro_f1": 0.0}
    exact = 0
    ps: list[float] = []
    rs: list[float] = []
    f1s: list[float] = []
    for exp, pred in zip(expected_sets, predicted_sets, strict=True):
        if exp == pred:
            exact += 1
        if not exp and not pred:
            ps.append(1.0)
            rs.append(1.0)
            f1s.append(1.0)
            continue
        tp = len(exp & pred)
        p = tp / len(pred) if pred else 0.0
        r = tp / len(exp) if exp else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) else 0.0
        ps.append(p)
        rs.append(r)
        f1s.append(f1)
    n = len(expected_sets)
    return {
        "exact_match": round(exact / n, 4),
        "precision": round(sum(ps) / n, 4),
        "recall": round(sum(rs) / n, 4),
        "macro_f1": round(sum(f1s) / n, 4),
    }
