"""Orchestrating service for Phase 9 Resolution Monitoring & Intelligent Escalation."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from functools import lru_cache

from app.monitoring.detector import assess_complaint_monitoring
from app.monitoring.escalation import build_escalation_recommendation
from app.monitoring.lifecycle import validate_transition
from app.monitoring.schemas import (
    DatasetMode,
    EscalationRecommendation,
    LifecycleAuditEvent,
    LifecycleState,
    LifecycleTransitionRequest,
    MonitoredComplaint,
    MonitoringCaseAssessment,
    ReviewEscalationRequest,
)


def _build_demo_cases(now: datetime) -> list[MonitoredComplaint]:
    return [
        MonitoredComplaint(
            case_id="mon-demo-001",
            reference_code="DEMO-MON-001",
            category="drainage",
            department_code=10,
            department_name="Municipal Administration & Urban Development",
            locality_label="Demo Sector Alpha (Fictional)",
            priority="high",
            status="in_progress",
            created_at=now - timedelta(days=9),
            last_department_update_at=now - timedelta(days=5),
            work_order_due_at=now - timedelta(days=2),
            part_of_recurring_cluster=True,
            is_simulated=True,
        ),
        MonitoredComplaint(
            case_id="mon-demo-002",
            reference_code="DEMO-MON-002",
            category="garbage",
            department_code=10,
            department_name="Municipal Administration & Urban Development",
            locality_label="Demo Colony Beta (Fictional)",
            priority="medium",
            status="awaiting_approval",
            created_at=now - timedelta(days=6),
            approval_requested_at=now - timedelta(days=4),
            has_before_evidence=False,
            has_after_evidence=False,
            is_simulated=True,
        ),
        MonitoredComplaint(
            case_id="mon-demo-003",
            reference_code="DEMO-MON-003",
            category="drinking_water",
            department_code=12,
            department_name="Panchayat Raj & Rural Development",
            locality_label="Demo Village Gamma (Fictional)",
            priority="high",
            status="reopened",
            created_at=now - timedelta(days=12),
            last_department_update_at=now - timedelta(days=4),
            reopen_count=2,
            citizen_rating=1,
            is_simulated=True,
        ),
        MonitoredComplaint(
            case_id="mon-demo-004",
            reference_code="DEMO-MON-004",
            category="streetlight",
            department_code=10,
            department_name="Municipal Administration & Urban Development",
            locality_label="Demo Ward Delta (Fictional)",
            priority="medium",
            status="resolved",
            created_at=now - timedelta(days=4),
            has_before_evidence=True,
            has_after_evidence=True,
            officer_confirmed=True,
            citizen_rating=5,
            is_simulated=True,
        ),
    ]


class ResolutionMonitoringService:
    """Tracks complaint lifecycle transitions, audit events, and human-gated escalations."""

    def __init__(self) -> None:
        now = datetime.now(UTC)
        self._demo_cases: dict[str, MonitoredComplaint] = {
            c.case_id: c for c in _build_demo_cases(now)
        }
        self._live_cases: dict[str, MonitoredComplaint] = {}
        self._audit_log: list[LifecycleAuditEvent] = []
        self._review_state: dict[str, dict] = {}

    def _store(self, dataset: DatasetMode) -> dict[str, MonitoredComplaint]:
        return self._demo_cases if dataset == "demo" else self._live_cases

    def list_assessments(self, *, dataset: DatasetMode) -> list[MonitoringCaseAssessment]:
        now = datetime.now(UTC)
        return [assess_complaint_monitoring(c, now=now) for c in self._store(dataset).values()]

    def get_overview(self, *, dataset: DatasetMode) -> dict:
        assessments = self.list_assessments(dataset=dataset)
        signal_counts: dict[str, int] = {}
        for a in assessments:
            for s in a.signals:
                signal_counts[s] = signal_counts.get(s, 0) + 1
        return {
            "dataset": dataset,
            "is_simulated": dataset == "demo",
            "total_monitored_cases": len(assessments),
            "overdue_cases": sum(1 for a in assessments if a.is_overdue),
            "escalation_recommendations": sum(
                1 for a in assessments if a.recommended_tier != "none"
            ),
            "eligible_for_closure": sum(1 for a in assessments if a.can_mark_resolved),
            "signal_counts": signal_counts,
            "audit_event_count": sum(
                1 for ev in self._audit_log if ev.is_simulated == (dataset == "demo")
            ),
            "note": (
                "DEMO DATA — Simulated monitoring records, not live government cases."
                if dataset == "demo"
                else (
                    "Live monitoring awaits remote Supabase migrations; "
                    "no synthetic data mixed in."
                )
            ),
        }

    def list_escalations(self, *, dataset: DatasetMode) -> list[EscalationRecommendation]:
        recs: list[EscalationRecommendation] = []
        for a in self.list_assessments(dataset=dataset):
            rec = build_escalation_recommendation(a)
            if rec is None:
                continue
            saved = self._review_state.get(rec.recommendation_id)
            if saved:
                rec.review_status = saved["decision"]
                rec.reviewed_by = saved["reviewed_by"]
                rec.review_notes = saved["notes"]
            recs.append(rec)
        return recs

    def review_escalation(
        self,
        rec_id: str,
        req: ReviewEscalationRequest,
        *,
        dataset: DatasetMode,
        reviewer_id: str,
    ) -> EscalationRecommendation | None:
        for rec in self.list_escalations(dataset=dataset):
            if rec.recommendation_id == rec_id:
                self._review_state[rec_id] = {
                    "decision": req.decision,
                    "reviewed_by": reviewer_id,
                    "notes": req.notes,
                }
                rec.review_status = req.decision
                rec.reviewed_by = reviewer_id
                rec.review_notes = req.notes
                return rec
        return None

    def transition_case(
        self,
        case_id: str,
        req: LifecycleTransitionRequest,
        *,
        dataset: DatasetMode,
        actor_id: str,
        actor_role: str,
    ) -> tuple[MonitoringCaseAssessment, LifecycleAuditEvent] | None:
        store = self._store(dataset)
        case = store.get(case_id)
        if case is None:
            return None

        old_status: LifecycleState = case.status
        validate_transition(
            from_status=old_status,
            to_status=req.to_status,
            has_evidence=(case.has_before_evidence or case.has_after_evidence),
            officer_confirmed=req.officer_confirmed or case.officer_confirmed,
        )

        now = datetime.now(UTC)
        case.status = req.to_status
        if req.to_status == "reopened":
            case.reopen_count += 1
        if req.officer_confirmed:
            case.officer_confirmed = True
        case.last_department_update_at = now

        event = LifecycleAuditEvent(
            event_id=str(uuid.uuid4()),
            case_id=case_id,
            from_status=old_status,
            to_status=req.to_status,
            actor_id=actor_id,
            actor_role=actor_role,
            notes=req.notes,
            occurred_at=now,
            is_simulated=case.is_simulated,
        )
        self._audit_log.append(event)
        return assess_complaint_monitoring(case, now=now), event


@lru_cache(maxsize=1)
def get_monitoring_service() -> ResolutionMonitoringService:
    return ResolutionMonitoringService()
