-- ============================================================================
-- PRAJAVOICE 360 — Phase 9 Migration 0011: Resolution Monitoring & Escalation
-- ============================================================================
-- Principles:
-- 1. Append-only auditable lifecycle transitions.
-- 2. Escalation recommendations ALWAYS require explicit officer approval
--    (`approval_required = true`, `auto_dispatched = false`).
-- 3. Zero unrestricted `USING (true)` or `WITH CHECK (true)` RLS policies.
-- ============================================================================

CREATE TABLE IF NOT EXISTS public.complaint_lifecycle_events (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id uuid NOT NULL REFERENCES public.complaints(id) ON DELETE CASCADE,
    from_status text NOT NULL,
    to_status text NOT NULL CHECK (to_status IN (
        'submitted',
        'triaged',
        'assigned',
        'in_progress',
        'awaiting_approval',
        'resolved',
        'closed',
        'reopened',
        'escalated',
        'rejected'
    )),
    actor_profile_id uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    actor_role text NOT NULL CHECK (actor_role IN ('citizen', 'officer', 'admin', 'system')),
    notes text NOT NULL DEFAULT '',
    is_simulated boolean NOT NULL DEFAULT false,
    occurred_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS idx_lifecycle_events_complaint_time
    ON public.complaint_lifecycle_events (complaint_id, occurred_at DESC);

CREATE TABLE IF NOT EXISTS public.escalation_recommendations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    recommendation_key text NOT NULL UNIQUE,
    complaint_id uuid NOT NULL REFERENCES public.complaints(id) ON DELETE CASCADE,
    tier text NOT NULL CHECK (tier IN (
        'level_1_reminder',
        'level_2_supervisor_review',
        'level_3_department_head_review'
    )),
    signals text[] NOT NULL DEFAULT '{}'::text[],
    rationale_en text NOT NULL,
    rationale_te text,
    approval_required boolean NOT NULL DEFAULT true CHECK (approval_required = true),
    auto_dispatched boolean NOT NULL DEFAULT false CHECK (auto_dispatched = false),
    review_status text NOT NULL DEFAULT 'pending_approval'
        CHECK (review_status IN ('pending_approval', 'approved', 'dismissed')),
    reviewed_by uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    reviewed_at timestamptz,
    review_notes text,
    is_simulated boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS idx_escalation_recs_status
    ON public.escalation_recommendations (review_status, tier, is_simulated, created_at DESC);

-- Prevent mutation of append-only lifecycle audit log (reuses Phase 2 trigger function if present)
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_proc p
        JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public' AND p.proname = 'prevent_audit_mutation'
    ) THEN
        DROP TRIGGER IF EXISTS trg_lifecycle_events_immutable
            ON public.complaint_lifecycle_events;
        CREATE TRIGGER trg_lifecycle_events_immutable
            BEFORE UPDATE OR DELETE ON public.complaint_lifecycle_events
            FOR EACH ROW EXECUTE FUNCTION public.prevent_audit_mutation();
    END IF;
END;
$$;

ALTER TABLE public.complaint_lifecycle_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.escalation_recommendations ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.complaint_lifecycle_events FROM anon, authenticated;
REVOKE ALL ON TABLE public.escalation_recommendations FROM anon, authenticated;

GRANT SELECT, INSERT ON TABLE public.complaint_lifecycle_events TO authenticated;
GRANT SELECT, UPDATE ON TABLE public.escalation_recommendations TO authenticated;

CREATE POLICY lifecycle_events_select_staff_or_owner
    ON public.complaint_lifecycle_events
    FOR SELECT
    TO authenticated
    USING (
        app_private.is_admin()
        OR app_private.is_active_officer()
        OR EXISTS (
            SELECT 1 FROM public.complaints c
            WHERE c.id = complaint_id AND c.citizen_id = (SELECT auth.uid())
        )
    );

CREATE POLICY lifecycle_events_insert_staff
    ON public.complaint_lifecycle_events
    FOR INSERT
    TO authenticated
    WITH CHECK (app_private.is_admin() OR app_private.is_active_officer());

CREATE POLICY escalation_recs_select_staff
    ON public.escalation_recommendations
    FOR SELECT
    TO authenticated
    USING (app_private.is_admin() OR app_private.is_active_officer());

CREATE POLICY escalation_recs_update_staff
    ON public.escalation_recommendations
    FOR UPDATE
    TO authenticated
    USING (app_private.is_admin() OR app_private.is_active_officer())
    WITH CHECK (
        (app_private.is_admin() OR app_private.is_active_officer())
        AND approval_required = true
        AND auto_dispatched = false
    );
