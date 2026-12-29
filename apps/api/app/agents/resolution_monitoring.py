"""Agent 7: Resolution Monitoring Agent — SLA & evidence verification checks."""

from __future__ import annotations

from app.agents.schemas import ResolutionMonitorOutput


def run_resolution_monitoring(
    *,
    days_open: int = 0,
    sla_days: int = 7,
    has_before_evidence: bool = False,
    has_after_evidence: bool = False,
    officer_confirmed: bool = False,
) -> ResolutionMonitorOutput:
    """Never marks a complaint resolved without verified evidence or authorized confirmation."""
    overdue = days_open > sla_days
    can_resolve = bool(officer_confirmed and (has_after_evidence or has_before_evidence))
    escalation = overdue and not officer_confirmed

    if can_resolve:
        en_msg = "Eligible for closure with authorized officer confirmation and evidence."
        te_msg = "అధికారి నిర్ధారణ మరియు ఆధారాలతో పరిష్కారం నమోదు చేయవచ్చు."
    elif escalation:
        en_msg = f"Overdue ({days_open} days open, SLA {sla_days}d). Escalation review recommended."
        te_msg = f"గడువు దాటింది ({days_open} రోజులు). ఉన్నతాధికారి సమీక్ష సిఫార్సు చేయబడింది."
    else:
        en_msg = (
            "Monitoring in progress. Verified evidence or officer confirmation "
            "required before closure."
        )
        te_msg = "పర్యవేక్షణ కొనసాగుతోంది. మూసివేతకు ఆధారం లేదా అధికారి నిర్ధారణ అవసరం."

    return ResolutionMonitorOutput(
        is_overdue=overdue,
        days_open=max(0, days_open),
        has_before_evidence=has_before_evidence,
        has_after_evidence=has_after_evidence,
        escalation_recommended=escalation,
        can_mark_resolved=can_resolve,
        monitoring_summary_en=en_msg,
        monitoring_summary_te=te_msg,
    )
