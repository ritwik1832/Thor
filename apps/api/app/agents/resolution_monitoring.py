"""Agent 7: Resolution Monitoring Agent — delegates to Phase 9 SLA & lifecycle engine."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.agents.schemas import ResolutionMonitorOutput
from app.monitoring.detector import assess_complaint_monitoring
from app.monitoring.schemas import MonitoredComplaint


def run_resolution_monitoring(
    *,
    days_open: int = 0,
    sla_days: int = 7,
    has_before_evidence: bool = False,
    has_after_evidence: bool = False,
    officer_confirmed: bool = False,
    reopen_count: int = 0,
    citizen_rating: int | None = None,
    part_of_recurring_cluster: bool = False,
) -> ResolutionMonitorOutput:
    """Never marks a complaint resolved without verified evidence or authorized confirmation."""
    now = datetime.now(UTC)
    case = MonitoredComplaint(
        case_id="agent7-eval",
        reference_code="EVAL",
        category="general_civic",
        department_code=12,
        department_name="Panchayat Raj & Rural Development",
        locality_label="Evaluation",
        status="in_progress",
        created_at=now - timedelta(days=max(0, days_open)),
        last_department_update_at=now,
        reopen_count=reopen_count,
        has_before_evidence=has_before_evidence,
        has_after_evidence=has_after_evidence,
        officer_confirmed=officer_confirmed,
        citizen_rating=citizen_rating,
        part_of_recurring_cluster=part_of_recurring_cluster,
    )
    assessment = assess_complaint_monitoring(case, now=now, sla_days_override=sla_days)
    escalation = bool(assessment.recommended_tier != "none") and not officer_confirmed
    return ResolutionMonitorOutput(
        is_overdue=assessment.is_overdue,
        days_open=assessment.days_open,
        has_before_evidence=has_before_evidence,
        has_after_evidence=has_after_evidence,
        escalation_recommended=escalation,
        can_mark_resolved=assessment.can_mark_resolved,
        monitoring_summary_en=assessment.summary_en,
        monitoring_summary_te=assessment.summary_te,
    )
