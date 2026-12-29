-- ============================================================================
-- PRAJAVOICE 360 — Phase 2 Migration 0003: Security Helpers, Grants & RLS
-- ============================================================================
-- Security Principles:
-- 1. Enable RLS on EVERY exposed table in `public`.
-- 2. NEVER trust roles from editable `auth.users.raw_user_meta_data`.
--    Role checks ALWAYS query `public.profiles` / `public.officers`.
-- 3. Explicit least-privilege GRANTs alongside RLS policies.
-- 4. NO unrestricted `USING (true)` policies on private citizen, complaint,
--    officer, intelligence, evidence, or audit tables.
-- 5. All SECURITY DEFINER helpers live in `app_private` with locked
--    `search_path = ''`.
-- ============================================================================

-- ============================================================================
-- 1. PRIVATE AUTHORIZATION HELPER FUNCTIONS (Not exposed via PostgREST)
-- ============================================================================

CREATE OR REPLACE FUNCTION app_private.current_profile_role()
RETURNS text
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = ''
AS $$
    SELECT p.role
    FROM public.profiles p
    WHERE p.id = (SELECT auth.uid())
      AND p.is_active = true
    LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION app_private.is_admin()
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = ''
AS $$
    SELECT coalesce(app_private.current_profile_role() = 'admin', false);
$$;

CREATE OR REPLACE FUNCTION app_private.is_active_officer()
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = ''
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.officers o
        JOIN public.profiles p ON p.id = o.profile_id
        WHERE o.profile_id = (SELECT auth.uid())
          AND o.is_active = true
          AND p.is_active = true
          AND p.role IN ('officer', 'admin')
    );
$$;

CREATE OR REPLACE FUNCTION app_private.officer_can_access_scope(
    p_department_id uuid,
    p_jurisdiction_id uuid
)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = ''
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.officers o
        JOIN public.profiles p ON p.id = o.profile_id
        WHERE o.profile_id = (SELECT auth.uid())
          AND o.is_active = true
          AND p.is_active = true
          AND p.role IN ('officer', 'admin')
          AND o.department_id = p_department_id
          AND (
              o.jurisdiction_scope = 'department_wide'
              OR (p_jurisdiction_id IS NOT NULL AND o.jurisdiction_id = p_jurisdiction_id)
          )
    );
$$;

CREATE OR REPLACE FUNCTION app_private.officer_can_approve_scope(
    p_department_id uuid,
    p_jurisdiction_id uuid
)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = ''
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.officers o
        JOIN public.profiles p ON p.id = o.profile_id
        WHERE o.profile_id = (SELECT auth.uid())
          AND o.is_active = true
          AND o.can_approve_work_orders = true
          AND p.is_active = true
          AND p.role IN ('officer', 'admin')
          AND o.department_id = p_department_id
          AND (
              o.jurisdiction_scope = 'department_wide'
              OR (p_jurisdiction_id IS NOT NULL AND o.jurisdiction_id = p_jurisdiction_id)
          )
    );
$$;

CREATE OR REPLACE FUNCTION app_private.citizen_owns_complaint(p_complaint_id uuid)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = ''
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.complaints c
        WHERE c.id = p_complaint_id
          AND c.citizen_id = (SELECT auth.uid())
    );
$$;

CREATE OR REPLACE FUNCTION app_private.officer_can_access_complaint(p_complaint_id uuid)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = ''
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.complaints c
        WHERE c.id = p_complaint_id
          AND (
              app_private.officer_can_access_scope(c.primary_department_id, c.jurisdiction_id)
              OR EXISTS (
                  SELECT 1
                  FROM public.complaint_assignments ca
                  WHERE ca.complaint_id = c.id
                    AND ca.assignment_status = 'active'
                    AND app_private.officer_can_access_scope(
                        ca.department_id,
                        coalesce(ca.jurisdiction_id, c.jurisdiction_id)
                    )
              )
              OR EXISTS (
                  SELECT 1
                  FROM public.complaint_issues ci
                  WHERE ci.complaint_id = c.id
                    AND ci.department_id IS NOT NULL
                    AND app_private.officer_can_access_scope(ci.department_id, c.jurisdiction_id)
              )
          )
    );
$$;

REVOKE ALL ON ALL FUNCTIONS IN SCHEMA app_private FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION app_private.current_profile_role() TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION app_private.is_admin() TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION app_private.is_active_officer() TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION app_private.officer_can_access_scope(uuid, uuid) TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION app_private.officer_can_approve_scope(uuid, uuid) TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION app_private.citizen_owns_complaint(uuid) TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION app_private.officer_can_access_complaint(uuid) TO authenticated, service_role;

-- Explicit execute grants for public helper functions
REVOKE EXECUTE ON FUNCTION public.generate_reference_code(text) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.generate_reference_code(text) TO authenticated, service_role;
REVOKE EXECUTE ON FUNCTION public.lookup_jurisdiction_by_point(double precision, double precision, text) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.lookup_jurisdiction_by_point(double precision, double precision, text) TO authenticated, service_role;

-- ============================================================================
-- 2. ENABLE ROW LEVEL SECURITY ON EVERY APPLICATION TABLE
-- ============================================================================

ALTER TABLE public.departments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.jurisdiction_boundaries ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.officers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.service_catalog ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.voice_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.complaints ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.complaint_issues ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.complaint_assignments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.complaint_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.duplicate_links ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.agent_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.risk_assessments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.work_orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.approvals ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.evidence_files ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.knowledge_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.document_chunks ENABLE ROW LEVEL SECURITY;

-- ============================================================================
-- 3. EXPLICIT LEAST-PRIVILEGE GRANTS
-- ============================================================================

REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC, anon, authenticated;

-- Non-sensitive civic catalog tables: read-only for anon & authenticated
GRANT SELECT ON public.departments, public.service_catalog TO anon, authenticated;

-- Authenticated baseline grants (all enforced by strict RLS policies below)
GRANT SELECT, UPDATE (full_name, phone, preferred_language) ON public.profiles TO authenticated;
GRANT SELECT ON public.jurisdiction_boundaries TO authenticated;
GRANT SELECT ON public.officers TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.voice_sessions TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.complaints TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.complaint_issues TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.complaint_assignments TO authenticated;
GRANT SELECT, INSERT ON public.complaint_history TO authenticated;
GRANT SELECT, UPDATE ON public.duplicate_links TO authenticated;
GRANT SELECT ON public.agent_runs TO authenticated;
GRANT SELECT, UPDATE ON public.risk_assessments TO authenticated;
GRANT SELECT ON public.audit_logs TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.work_orders TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.approvals TO authenticated;
GRANT SELECT, INSERT ON public.evidence_files TO authenticated;
GRANT SELECT ON public.knowledge_documents, public.document_chunks TO authenticated;

-- Admins manage master data & officer assignments via RLS-scoped policies
GRANT INSERT, UPDATE, DELETE ON public.departments, public.service_catalog,
    public.jurisdiction_boundaries, public.officers,
    public.knowledge_documents, public.document_chunks TO authenticated;

-- Trusted backend service_role retains full access for server-side workflows
GRANT ALL ON ALL TABLES IN SCHEMA public TO service_role;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO service_role;

-- ============================================================================
-- 4. RLS POLICIES
-- ============================================================================

-- --- departments (public reference catalog) ---
CREATE POLICY departments_read_active ON public.departments
    FOR SELECT TO anon, authenticated
    USING (is_active = true OR app_private.is_admin());

CREATE POLICY departments_admin_manage ON public.departments
    FOR ALL TO authenticated
    USING (app_private.is_admin())
    WITH CHECK (app_private.is_admin());

-- --- service_catalog (public reference catalog) ---
CREATE POLICY service_catalog_read_active ON public.service_catalog
    FOR SELECT TO anon, authenticated
    USING (is_active = true OR app_private.is_admin());

CREATE POLICY service_catalog_admin_manage ON public.service_catalog
    FOR ALL TO authenticated
    USING (app_private.is_admin())
    WITH CHECK (app_private.is_admin());

-- --- jurisdiction_boundaries (authenticated read, admin write) ---
CREATE POLICY jurisdictions_read_active ON public.jurisdiction_boundaries
    FOR SELECT TO authenticated
    USING (is_active = true OR app_private.is_admin());

CREATE POLICY jurisdictions_admin_manage ON public.jurisdiction_boundaries
    FOR ALL TO authenticated
    USING (app_private.is_admin())
    WITH CHECK (app_private.is_admin());

-- --- profiles (self view/update safe fields; no self role elevation) ---
CREATE POLICY profiles_select_self_or_admin ON public.profiles
    FOR SELECT TO authenticated
    USING (id = (SELECT auth.uid()) OR app_private.is_admin());

CREATE POLICY profiles_update_self_safe_fields ON public.profiles
    FOR UPDATE TO authenticated
    USING (id = (SELECT auth.uid()))
    WITH CHECK (
        id = (SELECT auth.uid())
        AND role = (SELECT p.role FROM public.profiles p WHERE p.id = (SELECT auth.uid()))
        AND is_active = (SELECT p.is_active FROM public.profiles p WHERE p.id = (SELECT auth.uid()))
    );

CREATE POLICY profiles_admin_update ON public.profiles
    FOR UPDATE TO authenticated
    USING (app_private.is_admin())
    WITH CHECK (app_private.is_admin());

-- --- officers (self view; admin manages assignments) ---
CREATE POLICY officers_select_self_or_admin ON public.officers
    FOR SELECT TO authenticated
    USING (profile_id = (SELECT auth.uid()) OR app_private.is_admin());

CREATE POLICY officers_admin_manage ON public.officers
    FOR ALL TO authenticated
    USING (app_private.is_admin())
    WITH CHECK (app_private.is_admin());

-- --- voice_sessions (citizen owns their sessions; admin audits) ---
CREATE POLICY voice_sessions_select_own_or_admin ON public.voice_sessions
    FOR SELECT TO authenticated
    USING (citizen_id = (SELECT auth.uid()) OR app_private.is_admin());

CREATE POLICY voice_sessions_insert_own ON public.voice_sessions
    FOR INSERT TO authenticated
    WITH CHECK (citizen_id = (SELECT auth.uid()));

CREATE POLICY voice_sessions_update_own ON public.voice_sessions
    FOR UPDATE TO authenticated
    USING (citizen_id = (SELECT auth.uid()))
    WITH CHECK (citizen_id = (SELECT auth.uid()));

-- --- complaints (strict citizen isolation & dept/jurisdiction officer scope) ---
CREATE POLICY complaints_select_authorized ON public.complaints
    FOR SELECT TO authenticated
    USING (
        citizen_id = (SELECT auth.uid())
        OR app_private.is_admin()
        OR app_private.officer_can_access_complaint(id)
    );

CREATE POLICY complaints_insert_citizen_self ON public.complaints
    FOR INSERT TO authenticated
    WITH CHECK (
        citizen_id = (SELECT auth.uid())
        AND status = 'submitted'
    );

CREATE POLICY complaints_update_authorized_officer_or_admin ON public.complaints
    FOR UPDATE TO authenticated
    USING (
        app_private.is_admin()
        OR app_private.officer_can_access_complaint(id)
    )
    WITH CHECK (
        app_private.is_admin()
        OR app_private.officer_can_access_complaint(id)
    );

-- --- complaint_issues ---
CREATE POLICY complaint_issues_select_authorized ON public.complaint_issues
    FOR SELECT TO authenticated
    USING (
        app_private.citizen_owns_complaint(complaint_id)
        OR app_private.is_admin()
        OR app_private.officer_can_access_complaint(complaint_id)
    );

CREATE POLICY complaint_issues_insert_authorized ON public.complaint_issues
    FOR INSERT TO authenticated
    WITH CHECK (
        app_private.citizen_owns_complaint(complaint_id)
        OR app_private.is_admin()
        OR app_private.officer_can_access_complaint(complaint_id)
    );

CREATE POLICY complaint_issues_update_officer_or_admin ON public.complaint_issues
    FOR UPDATE TO authenticated
    USING (
        app_private.is_admin()
        OR app_private.officer_can_access_complaint(complaint_id)
    )
    WITH CHECK (
        app_private.is_admin()
        OR app_private.officer_can_access_complaint(complaint_id)
    );

-- --- complaint_assignments ---
CREATE POLICY assignments_select_authorized ON public.complaint_assignments
    FOR SELECT TO authenticated
    USING (
        app_private.citizen_owns_complaint(complaint_id)
        OR app_private.is_admin()
        OR app_private.officer_can_access_complaint(complaint_id)
    );

CREATE POLICY assignments_insert_admin_or_scoped_officer ON public.complaint_assignments
    FOR INSERT TO authenticated
    WITH CHECK (
        app_private.is_admin()
        OR app_private.officer_can_access_scope(department_id, jurisdiction_id)
    );

CREATE POLICY assignments_update_admin_or_scoped_officer ON public.complaint_assignments
    FOR UPDATE TO authenticated
    USING (
        app_private.is_admin()
        OR app_private.officer_can_access_complaint(complaint_id)
    )
    WITH CHECK (
        app_private.is_admin()
        OR app_private.officer_can_access_scope(department_id, jurisdiction_id)
    );

-- --- complaint_history (citizens see citizen-visible progress only) ---
CREATE POLICY history_select_authorized ON public.complaint_history
    FOR SELECT TO authenticated
    USING (
        (app_private.citizen_owns_complaint(complaint_id) AND is_citizen_visible = true)
        OR app_private.is_admin()
        OR app_private.officer_can_access_complaint(complaint_id)
    );

CREATE POLICY history_insert_authorized ON public.complaint_history
    FOR INSERT TO authenticated
    WITH CHECK (
        (
            app_private.citizen_owns_complaint(complaint_id)
            AND actor_type = 'citizen'
            AND actor_profile_id = (SELECT auth.uid())
        )
        OR (
            app_private.officer_can_access_complaint(complaint_id)
            AND actor_type = 'officer'
            AND actor_profile_id = (SELECT auth.uid())
        )
        OR (
            app_private.is_admin()
            AND actor_type = 'admin'
            AND actor_profile_id = (SELECT auth.uid())
        )
    );

-- --- duplicate_links (officers & admins only) ---
CREATE POLICY duplicate_links_select_officer_or_admin ON public.duplicate_links
    FOR SELECT TO authenticated
    USING (
        app_private.is_admin()
        OR app_private.officer_can_access_complaint(source_complaint_id)
        OR app_private.officer_can_access_complaint(target_complaint_id)
    );

CREATE POLICY duplicate_links_update_officer_or_admin ON public.duplicate_links
    FOR UPDATE TO authenticated
    USING (
        app_private.is_admin()
        OR app_private.officer_can_access_complaint(source_complaint_id)
    )
    WITH CHECK (
        app_private.is_admin()
        OR app_private.officer_can_access_complaint(source_complaint_id)
    );

-- --- agent_runs (restricted to admins & scoped officers; never exposed to citizens) ---
CREATE POLICY agent_runs_select_officer_or_admin ON public.agent_runs
    FOR SELECT TO authenticated
    USING (
        app_private.is_admin()
        OR (complaint_id IS NOT NULL AND app_private.officer_can_access_complaint(complaint_id))
    );

-- --- risk_assessments (officers & admins only) ---
CREATE POLICY risk_assessments_select_officer_or_admin ON public.risk_assessments
    FOR SELECT TO authenticated
    USING (
        app_private.is_admin()
        OR (complaint_id IS NOT NULL AND app_private.officer_can_access_complaint(complaint_id))
    );

CREATE POLICY risk_assessments_update_officer_or_admin ON public.risk_assessments
    FOR UPDATE TO authenticated
    USING (
        app_private.is_admin()
        OR (complaint_id IS NOT NULL AND app_private.officer_can_access_complaint(complaint_id))
    )
    WITH CHECK (
        app_private.is_admin()
        OR (complaint_id IS NOT NULL AND app_private.officer_can_access_complaint(complaint_id))
    );

-- --- audit_logs (admins only; immutable via trigger) ---
CREATE POLICY audit_logs_select_admin_only ON public.audit_logs
    FOR SELECT TO authenticated
    USING (app_private.is_admin());

-- --- work_orders (citizens view own complaint work order status; officers operate within scope) ---
CREATE POLICY work_orders_select_authorized ON public.work_orders
    FOR SELECT TO authenticated
    USING (
        app_private.citizen_owns_complaint(complaint_id)
        OR app_private.is_admin()
        OR app_private.officer_can_access_complaint(complaint_id)
    );

CREATE POLICY work_orders_insert_officer_or_admin ON public.work_orders
    FOR INSERT TO authenticated
    WITH CHECK (
        app_private.is_admin()
        OR (
            app_private.officer_can_access_complaint(complaint_id)
            AND origin = 'human_created'
            AND status IN ('pending_approval', 'ai_recommendation')
        )
    );

CREATE POLICY work_orders_update_authorized ON public.work_orders
    FOR UPDATE TO authenticated
    USING (
        app_private.is_admin()
        OR app_private.officer_can_access_complaint(complaint_id)
    )
    WITH CHECK (
        app_private.is_admin()
        OR (
            app_private.officer_can_access_complaint(complaint_id)
            AND (
                status NOT IN ('approved', 'in_progress', 'completed')
                OR (
                    approved_by = (SELECT auth.uid())
                    AND app_private.officer_can_approve_scope(
                        department_id,
                        (SELECT c.jurisdiction_id FROM public.complaints c WHERE c.id = complaint_id)
                    )
                )
            )
        )
    );

-- --- approvals (officers & admins; approval decisions require approver authority) ---
CREATE POLICY approvals_select_authorized ON public.approvals
    FOR SELECT TO authenticated
    USING (
        app_private.is_admin()
        OR (complaint_id IS NOT NULL AND app_private.officer_can_access_complaint(complaint_id))
        OR (
            work_order_id IS NOT NULL
            AND EXISTS (
                SELECT 1
                FROM public.work_orders wo
                WHERE wo.id = work_order_id
                  AND app_private.officer_can_access_complaint(wo.complaint_id)
            )
        )
    );

CREATE POLICY approvals_insert_officer_or_admin ON public.approvals
    FOR INSERT TO authenticated
    WITH CHECK (
        app_private.is_admin()
        OR (
            decision = 'pending'
            AND complaint_id IS NOT NULL
            AND app_private.officer_can_access_complaint(complaint_id)
        )
    );

CREATE POLICY approvals_update_approver_or_admin ON public.approvals
    FOR UPDATE TO authenticated
    USING (
        app_private.is_admin()
        OR (
            complaint_id IS NOT NULL
            AND app_private.officer_can_access_complaint(complaint_id)
        )
    )
    WITH CHECK (
        app_private.is_admin()
        OR (
            approver_profile_id = (SELECT auth.uid())
            AND complaint_id IS NOT NULL
            AND (
                SELECT app_private.officer_can_approve_scope(
                    c.primary_department_id,
                    c.jurisdiction_id
                )
                FROM public.complaints c
                WHERE c.id = complaint_id
            )
        )
    );

-- --- evidence_files ---
CREATE POLICY evidence_select_authorized ON public.evidence_files
    FOR SELECT TO authenticated
    USING (
        app_private.citizen_owns_complaint(complaint_id)
        OR app_private.is_admin()
        OR app_private.officer_can_access_complaint(complaint_id)
    );

CREATE POLICY evidence_insert_authorized ON public.evidence_files
    FOR INSERT TO authenticated
    WITH CHECK (
        uploaded_by = (SELECT auth.uid())
        AND (
            app_private.citizen_owns_complaint(complaint_id)
            OR app_private.officer_can_access_complaint(complaint_id)
            OR app_private.is_admin()
        )
    );

-- --- knowledge_documents & document_chunks (internal reference readable by officers/admins) ---
CREATE POLICY knowledge_docs_select_officer_or_admin ON public.knowledge_documents
    FOR SELECT TO authenticated
    USING (
        app_private.is_admin()
        OR (is_active = true AND app_private.is_active_officer())
    );

CREATE POLICY knowledge_docs_admin_manage ON public.knowledge_documents
    FOR ALL TO authenticated
    USING (app_private.is_admin())
    WITH CHECK (app_private.is_admin());

CREATE POLICY document_chunks_select_officer_or_admin ON public.document_chunks
    FOR SELECT TO authenticated
    USING (
        app_private.is_admin()
        OR app_private.is_active_officer()
    );

CREATE POLICY document_chunks_admin_manage ON public.document_chunks
    FOR ALL TO authenticated
    USING (app_private.is_admin())
    WITH CHECK (app_private.is_admin());
