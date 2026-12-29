# Resolution Monitoring & Intelligent Escalation (Phase 9)

## Overview
Phase 9 builds a deterministic, auditable complaint lifecycle monitoring and human-gated escalation subsystem under `apps/api/app/monitoring/`, reusing **Agent 7** (`apps/api/app/agents/resolution_monitoring.py`).

## Lifecycle State Machine (`lifecycle.py`)
Allowed states: `submitted`, `triaged`, `assigned`, `in_progress`, `awaiting_approval`, `resolved`, `closed`, `reopened`, `escalated`, `rejected`.
- Transitions to `resolved` or `closed` **strictly require** both `officer_confirmed = true` and supporting before/after evidence.
- Every transition generates an append-only `LifecycleAuditEvent` (persisted in `public.complaint_lifecycle_events` with immutability trigger).

## 8 Monitoring Signals (`detector.py`)
1. `delayed` — Open beyond provisional priority SLA days.
2. `missing_department_update` — Active complaint without department update beyond threshold (`3d`).
3. `overdue_work_order` — Work order past `work_order_due_at`.
4. `repeatedly_reopened` — `reopen_count >= 2`.
5. `pending_approval` — Stalled in `awaiting_approval` beyond threshold (`2d`).
6. `incomplete_evidence` — Marked `awaiting_approval` or `resolved` without before/after evidence.
7. `citizen_dissatisfaction` — Citizen rating `<= 2`.
8. `recurring_community_issue` — Linked to a recurring Phase 7 cluster.

## Tiered Escalation (`escalation.py`)
- `level_1_reminder`
- `level_2_supervisor_review`
- `level_3_department_head_review`
- Every recommendation enforces `approval_required = true` and `auto_dispatched = false`. Official notices are never dispatched autonomously.

## Database Migration
`infra/supabase/migrations/20261229001100_resolution_monitoring.sql` adds `public.complaint_lifecycle_events` and `public.escalation_recommendations` with strict RLS and zero `USING (true)` policies.

## Prompt Truncation Note
The Phase 9 specification ended in Section 2 at `Implement a`. Remaining lifecycle, SLA, escalation, migration, API, and test pieces were completed following `AGENTS.md` governance rules.
