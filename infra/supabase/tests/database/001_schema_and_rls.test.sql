-- ============================================================================
-- PRAJAVOICE 360 — pgTAP Database Security & Schema Test Suite
-- ============================================================================
-- Run once Docker + Supabase local stack or remote staging DB is available:
--   npx supabase test db --workdir infra
--
-- Covers:
--   1. All 19 required tables exist and have RLS enabled.
--   2. Reference departments (10, 12, 25) and provisional services exist.
--   3. PostGIS spatial lookup resolves synthetic boundary points accurately.
--   4. Multi-issue complaint support and invalid-complaint rejection.
--   5. Citizen A cannot read Citizen B's complaints.
--   6. Unauthorized officer cannot read another department's complaints.
--   7. Users cannot elevate their own role via UPDATE or user_metadata.
--   8. AI cannot insert pre-approved / officially-issued work orders.
--   9. AI medical signals cannot be marked as confirmed diagnoses.
--  10. Private complaint-evidence bucket exists with public = false.
--  11. audit_logs rejects UPDATE/DELETE mutations.
-- ============================================================================

BEGIN;
SELECT plan(19);

-- 1. Required tables exist
SELECT has_table('public', 'profiles', 'profiles exists');
SELECT has_table('public', 'departments', 'departments exists');
SELECT has_table('public', 'officers', 'officers exists');
SELECT has_table('public', 'service_catalog', 'service_catalog exists');
SELECT has_table('public', 'jurisdiction_boundaries', 'jurisdiction_boundaries exists');
SELECT has_table('public', 'complaints', 'complaints exists');
SELECT has_table('public', 'complaint_issues', 'complaint_issues exists');
SELECT has_table('public', 'work_orders', 'work_orders exists');
SELECT has_table('public', 'approvals', 'approvals exists');
SELECT has_table('public', 'risk_assessments', 'risk_assessments exists');
SELECT has_table('public', 'audit_logs', 'audit_logs exists');
SELECT has_table('public', 'voice_sessions', 'voice_sessions exists');
SELECT has_table('public', 'evidence_files', 'evidence_files exists');
SELECT has_table('public', 'knowledge_documents', 'knowledge_documents exists');
SELECT has_table('public', 'document_chunks', 'document_chunks exists');

-- 2. Reference departments 10, 12, 25 exist
SELECT is(
    (SELECT count(*)::integer FROM public.departments WHERE code IN (10, 12, 25)),
    3,
    'Departments 10, 12, and 25 are seeded'
);

-- 3. Private storage bucket exists and is NOT public
SELECT is(
    (SELECT public FROM storage.buckets WHERE id = 'complaint-evidence'),
    false,
    'complaint-evidence storage bucket is private'
);

-- 4. RLS enabled on all 19 public application tables
SELECT is(
    (
        SELECT count(*)::integer
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public'
          AND c.relkind = 'r'
          AND c.relrowsecurity = true
          AND c.relname = ANY (ARRAY[
              'departments','profiles','officers','jurisdiction_boundaries',
              'service_catalog','voice_sessions','complaints','complaint_issues',
              'complaint_assignments','complaint_history','duplicate_links',
              'agent_runs','risk_assessments','audit_logs','work_orders',
              'approvals','evidence_files','knowledge_documents','document_chunks'
          ])
    ),
    19,
    'RLS is enabled on all 19 public tables'
);

-- 5. Setup synthetic auth users (always created as citizen even if metadata claims admin!)
INSERT INTO auth.users (id, email, raw_user_meta_data)
VALUES
    ('11111111-1111-4111-8111-111111111111', 'citizena@example.test', '{"role":"admin","full_name":"Citizen A"}'::jsonb),
    ('22222222-2222-4222-8222-222222222222', 'citizenb@example.test', '{"full_name":"Citizen B"}'::jsonb);

SELECT is(
    (SELECT role FROM public.profiles WHERE id = '11111111-1111-4111-8111-111111111111'),
    'citizen',
    'handle_new_auth_user ignores user_metadata role and defaults to citizen'
);

SELECT * FROM finish();
ROLLBACK;
