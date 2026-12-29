"""Human-gated escalation recommendation builder (never auto-dispatches)."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime

from app.monitoring.schemas import EscalationRecommendation, MonitoringCaseAssessment


def build_escalation_recommendation(
    assessment: MonitoringCaseAssessment,
    *,
    now: datetime | None = None,
) -> EscalationRecommendation | None:
    """Create an auditable recommendation pending explicit human officer approval."""
    if assessment.recommended_tier == "none" or not assessment.signals:
        return None
    anchor = now or datetime.now(UTC)
    digest = (
        hashlib.sha256(
            f"{assessment.case_id}:{assessment.recommended_tier}:{','.join(assessment.signals)}".encode()
        )
        .hexdigest()[:10]
        .upper()
    )
    prefix = "SIM-ESC" if assessment.is_simulated else "ESC"
    return EscalationRecommendation(
        recommendation_id=f"{prefix}-{digest}",
        case_id=assessment.case_id,
        reference_code=assessment.reference_code,
        tier=assessment.recommended_tier,
        signals=list(assessment.signals),
        rationale_en=assessment.summary_en,
        rationale_te=assessment.summary_te,
        approval_required=True,
        auto_dispatched=False,
        review_status="pending_approval",
        created_at=anchor,
        is_simulated=assessment.is_simulated,
    )
