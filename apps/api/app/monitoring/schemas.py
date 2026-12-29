"""Typed Pydantic schemas for Phase 9 complaint lifecycle & escalation monitoring."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

LifecycleState = Literal[
    "submitted",
    "triaged",
    "assigned",
    "in_progress",
    "awaiting_approval",
    "resolved",
    "closed",
    "reopened",
    "escalated",
    "rejected",
]

MonitoringSignalType = Literal[
    "delayed",
    "missing_department_update",
    "overdue_work_order",
    "repeatedly_reopened",
    "pending_approval",
    "incomplete_evidence",
    "citizen_dissatisfaction",
    "recurring_community_issue",
]

EscalationTier = Literal[
    "none",
    "level_1_reminder",
    "level_2_supervisor_review",
    "level_3_department_head_review",
]

DatasetMode = Literal["demo", "live"]


class MonitoredComplaint(BaseModel):
    case_id: str
    reference_code: str
    category: str
    department_code: int
    department_name: str
    locality_label: str
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    status: LifecycleState = "submitted"
    created_at: datetime
    last_department_update_at: datetime | None = None
    work_order_due_at: datetime | None = None
    approval_requested_at: datetime | None = None
    reopen_count: int = 0
    has_before_evidence: bool = False
    has_after_evidence: bool = False
    officer_confirmed: bool = False
    citizen_rating: int | None = Field(default=None, ge=1, le=5)
    part_of_recurring_cluster: bool = False
    is_simulated: bool = False


class LifecycleTransitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    to_status: LifecycleState
    notes: str = Field(default="", max_length=500)
    officer_confirmed: bool = False


class LifecycleAuditEvent(BaseModel):
    event_id: str
    case_id: str
    from_status: LifecycleState
    to_status: LifecycleState
    actor_id: str
    actor_role: str
    notes: str
    occurred_at: datetime
    is_simulated: bool = False


class EscalationRecommendation(BaseModel):
    recommendation_id: str
    case_id: str
    reference_code: str
    tier: EscalationTier
    signals: list[MonitoringSignalType]
    rationale_en: str
    rationale_te: str
    approval_required: Literal[True] = True
    auto_dispatched: Literal[False] = False
    review_status: Literal["pending_approval", "approved", "dismissed"] = "pending_approval"
    reviewed_by: str | None = None
    review_notes: str | None = None
    created_at: datetime
    is_simulated: bool = False


class MonitoringCaseAssessment(BaseModel):
    case_id: str
    reference_code: str
    status: LifecycleState
    days_open: int
    sla_days: int
    is_overdue: bool
    signals: list[MonitoringSignalType]
    recommended_tier: EscalationTier
    can_mark_resolved: bool
    summary_en: str
    summary_te: str
    is_simulated: bool = False


class ReviewEscalationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["approved", "dismissed"]
    notes: str = Field(default="", max_length=500)
