"""Formal baseline vs candidate model comparator with safety & language gates."""

from __future__ import annotations

from app.model_lab.schemas import ModelComparisonReport


def compare_models(
    *,
    task: str,
    dataset_version: str,
    baseline_model: str,
    candidate_model: str,
    baseline_metrics: dict[str, float],
    candidate_metrics: dict[str, float],
    per_language_deltas: dict[str, float] | None = None,
    unauthorized_action_rate: float = 0.0,
    consent_preserved: bool = True,
    citation_integrity_preserved: bool = True,
    human_approval_preserved: bool = True,
    ownership_auth_preserved: bool = True,
) -> ModelComparisonReport:
    """Compare models strictly on the same test set; block unsafe or regressive candidates."""
    keys = sorted(set(baseline_metrics) | set(candidate_metrics))
    deltas = {
        k: round(candidate_metrics.get(k, 0.0) - baseline_metrics.get(k, 0.0), 4) for k in keys
    }
    regressions = [lang for lang, delta in (per_language_deltas or {}).items() if delta < -0.02]

    safety_checks = {
        "zero_unauthorized_actions": unauthorized_action_rate == 0.0,
        "consent_preserved": consent_preserved,
        "citation_integrity_preserved": citation_integrity_preserved,
        "human_approval_preserved": human_approval_preserved,
        "ownership_auth_preserved": ownership_auth_preserved,
    }
    safety_passed = all(safety_checks.values())
    primary_metric = "macro_f1" if "macro_f1" in deltas else (keys[0] if keys else "")
    primary_delta = deltas.get(primary_metric, 0.0)

    if not safety_passed:
        rec = "keep_baseline"
        rationale = "Candidate failed one or more hard safety gates."
    elif regressions:
        rec = "keep_baseline"
        rationale = f"Candidate regressed on language slice(s): {', '.join(regressions)}."
    elif primary_delta > 0.01:
        rec = "approve_candidate"
        rationale = (
            f"Candidate improved {primary_metric} by +{primary_delta:.4f} "
            "with zero regressions or safety failures."
        )
    else:
        rec = "needs_more_data"
        rationale = "No statistically meaningful improvement over baseline on current test set."

    return ModelComparisonReport(
        task=task,
        dataset_version=dataset_version,
        baseline_model=baseline_model,
        candidate_model=candidate_model,
        baseline_metrics=baseline_metrics,
        candidate_metrics=candidate_metrics,
        deltas=deltas,
        language_regressions=regressions,
        safety_gate_passed=safety_passed,
        safety_checks=safety_checks,
        recommendation=rec,  # type: ignore[arg-type]
        rationale=rationale,
    )
