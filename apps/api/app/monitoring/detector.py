"""Detects all 8 Phase 9 lifecycle monitoring signals deterministically."""

from __future__ import annotations

from datetime import UTC, datetime

from app.monitoring.schemas import (
    EscalationTier,
    MonitoredComplaint,
    MonitoringCaseAssessment,
    MonitoringSignalType,
)
from app.monitoring.sla_policy import SlaPolicy


def recommend_escalation_tier(
    signals: list[MonitoringSignalType], is_overdue: bool
) -> EscalationTier:
    if not signals:
        return "none"
    severe = {
        "repeatedly_reopened",
        "recurring_community_issue",
        "overdue_work_order",
        "citizen_dissatisfaction",
    }
    if len(set(signals) & severe) >= 2 or "repeatedly_reopened" in signals:
        return "level_3_department_head_review"
    if is_overdue or "overdue_work_order" in signals or "pending_approval" in signals:
        return "level_2_supervisor_review"
    return "level_1_reminder"


def assess_complaint_monitoring(
    case: MonitoredComplaint,
    *,
    now: datetime | None = None,
    policy: SlaPolicy | None = None,
    sla_days_override: int | None = None,
) -> MonitoringCaseAssessment:
    """Evaluate all 8 monitoring conditions without auto-closing or auto-escalating."""
    anchor = now or datetime.now(UTC)
    pol = policy or SlaPolicy()
    sla_days = pol.sla_days_for(case.priority, override_days=sla_days_override)
    days_open = max(0, (anchor - case.created_at).days)
    is_active = case.status not in ("closed", "rejected")
    is_overdue = is_active and case.status != "resolved" and days_open > sla_days

    signals: list[MonitoringSignalType] = []
    if is_overdue:
        signals.append("delayed")

    if is_active and case.status in ("assigned", "in_progress", "triaged", "reopened"):
        last_upd = case.last_department_update_at or case.created_at
        if (anchor - last_upd).days >= pol.missing_update_days:
            signals.append("missing_department_update")

    if (
        is_active
        and case.status != "resolved"
        and case.work_order_due_at is not None
        and anchor > case.work_order_due_at
    ):
        signals.append("overdue_work_order")

    if case.reopen_count >= pol.reopen_threshold:
        signals.append("repeatedly_reopened")

    if (
        case.status == "awaiting_approval"
        and case.approval_requested_at is not None
        and (anchor - case.approval_requested_at).days >= pol.pending_approval_days
    ):
        signals.append("pending_approval")

    if case.status in ("resolved", "awaiting_approval") and not (
        case.has_after_evidence or case.has_before_evidence
    ):
        signals.append("incomplete_evidence")

    if case.citizen_rating is not None and case.citizen_rating <= pol.dissatisfaction_rating_max:
        signals.append("citizen_dissatisfaction")

    if is_active and case.part_of_recurring_cluster:
        signals.append("recurring_community_issue")

    tier = recommend_escalation_tier(signals, is_overdue=is_overdue)
    can_resolve = bool(
        case.officer_confirmed and (case.has_after_evidence or case.has_before_evidence)
    )

    if can_resolve and not signals:
        en_msg = "Eligible for closure with authorized officer confirmation and evidence."
        te_msg = "అధికారి నిర్ధారణ మరియు ఆధారాలతో పరిష్కారం నమోదు చేయవచ్చు."
    elif signals:
        en_msg = (
            f"Detected {len(signals)} monitoring signal(s): {', '.join(signals)}. "
            f"Recommended action: {tier.replace('_', ' ')} (requires officer approval)."
        )
        te_msg = f"{len(signals)} పర్యవేక్షణ సంకేతాలు గుర్తించబడ్డాయి. తదుపరి చర్యకు అధికారి ఆమోదం అవసరం."
    else:
        en_msg = (
            "Monitoring in progress. Verified evidence or officer confirmation "
            "required before closure."
        )
        te_msg = "పర్యవేక్షణ కొనసాగుతోంది. మూసివేతకు ఆధారం లేదా అధికారి నిర్ధారణ అవసరం."

    return MonitoringCaseAssessment(
        case_id=case.case_id,
        reference_code=case.reference_code,
        status=case.status,
        days_open=days_open,
        sla_days=sla_days,
        is_overdue=is_overdue,
        signals=signals,
        recommended_tier=tier,
        can_mark_resolved=can_resolve,
        summary_en=en_msg,
        summary_te=te_msg,
        is_simulated=case.is_simulated,
    )
