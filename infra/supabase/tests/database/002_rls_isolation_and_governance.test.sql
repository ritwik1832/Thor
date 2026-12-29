-- ============================================================================
-- PRAJAVOICE 360 — pgTAP RLS Isolation, PostGIS & Governance Test Suite
-- ============================================================================
-- Run via: npx supabase test db --workdir infra
-- ============================================================================

BEGIN;
SELECT plan(14);

-- Seed synthetic users (Citizen A, Citizen B, Officer Dept 10 Ward 01, Officer Dept 12 GP 01)
INSERT INTO auth.users (id, email, raw_user_meta_data)
VALUES
    ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', 'a@test.local', '{"full_name":"Citizen A"}'::jsonb),
    ('bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', 'b@test.local', '{"full_name":"Citizen B"}'::jsonb),
    ('cccccccc-cccc-4ccc-8ccc-cccccccccccc', 'off10@test.local', '{"full_name":"Officer Urban"}'::jsonb),
    ('dddddddd-dddd-4ddd-8ddd-dddddddddddd', 'off12@test.local', '{"full_name":"Officer Rural"}'::jsonb);

-- Promote test officers using trusted postgres role (simulating service_role admin setup)
UPDATE public.profiles SET role = 'officer'
WHERE id IN ('cccccccc-cccc-4ccc-8ccc-cccccccccccc', 'dddddddd-dddd-4ddd-8ddd-dddddddddddd');

INSERT INTO public.officers (profile_id, department_id, employee_code, designation, jurisdiction_id, jurisdiction_scope, can_approve_work_orders)
VALUES
    (
        'cccccccc-cccc-4ccc-8ccc-cccccccccccc',
        (SELECT id FROM public.departments WHERE code = 10),
        'EMP-SYN-10',
        'Ward Officer',
        (SELECT id FROM public.jurisdiction_boundaries WHERE code = 'SYN-URBAN-WARD-01'),
        'assigned_jurisdiction',
        true
    ),
    (
        'dddddddd-dddd-4ddd-8ddd-dddddddddddd',
        (SELECT id FROM public.departments WHERE code = 12),
        'EMP-SYN-12',
        'Panchayat Officer',
        (SELECT id FROM public.jurisdiction_boundaries WHERE code = 'SYN-RURAL-GP-01'),
        'assigned_jurisdiction',
        false
    );

-- 1. PostGIS lookup resolves synthetic urban point
SELECT is(
    (SELECT code FROM public.lookup_jurisdiction_by_point(17.3750, 78.4250, 'urban') LIMIT 1),
    'SYN-URBAN-WARD-01',
    'PostGIS lookup resolves synthetic urban ward polygon'
);

-- 2. Invalid complaint without description/transcript is rejected
SELECT throws_ok(
    $$INSERT INTO public.complaints (citizen_id, original_language) VALUES ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', 'en')$$,
    '23514',
    NULL,
    'Complaint missing description and transcript is rejected by CHECK constraint'
);

-- 3. Invalid complaint with unpaired latitude (no longitude) is rejected
SELECT throws_ok(
    $$INSERT INTO public.complaints (citizen_id, description_en, latitude) VALUES ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', 'Leak', 17.37)$$,
    '23514',
    NULL,
    'Complaint with unpaired latitude/longitude is rejected'
);

-- 4. Valid complaint with coordinates auto-populates location_point & synthetic jurisdiction
INSERT INTO public.complaints (id, citizen_id, description_en, description_te, latitude, longitude, primary_department_id)
VALUES (
    'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee',
    'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
    'Overflowing drain and broken streetlight',
    'డ్రైనేజీ పొంగిపొర్లుతోంది మరియు వీధి దీపం పనిచేయడం లేదు',
    17.3750,
    78.4250,
    (SELECT id FROM public.departments WHERE code = 10)
);

SELECT ok(
    (SELECT location_point IS NOT NULL FROM public.complaints WHERE id = 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee'),
    'Complaint trigger populates PostGIS location_point from lat/lng'
);

SELECT is(
    (SELECT jb.code FROM public.complaints c JOIN public.jurisdiction_boundaries jb ON jb.id = c.jurisdiction_id WHERE c.id = 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee'),
    'SYN-URBAN-WARD-01',
    'Complaint trigger assigns matching synthetic jurisdiction via PostGIS'
);

-- 5. Multiple independent issues can live under one complaint
INSERT INTO public.complaint_issues (complaint_id, issue_number, category_label, summary_en, department_id)
VALUES
    ('eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee', 1, 'drainage', 'Overflowing drain near junction', (SELECT id FROM public.departments WHERE code = 10)),
    ('eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee', 2, 'streetlights', 'Two streetlights offline', (SELECT id FROM public.departments WHERE code = 10));

SELECT is(
    (SELECT count(*)::integer FROM public.complaint_issues WHERE complaint_id = 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee'),
    2,
    'Multiple independent issues stored under one complaint'
);

-- 6. AI cannot insert pre-approved or officially issued work order
SELECT throws_ok(
    $$INSERT INTO public.work_orders (complaint_id, department_id, origin, status, title_en, action_summary_en)
      VALUES ('eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee', (SELECT id FROM public.departments WHERE code = 10), 'ai_recommendation', 'approved', 'Auto Dispatch', 'Claimed official')$$,
    '23514',
    NULL,
    'AI-recommended work order cannot start in approved status'
);

-- 7. AI medical signal cannot be stored as confirmed diagnosis
SELECT throws_ok(
    $$INSERT INTO public.risk_assessments (complaint_id, risk_category, risk_level, explanation_en, confidence, is_medical_signal, is_confirmed_diagnosis)
      VALUES ('eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee', 'public_health', 'high', 'Suspected signal', 0.80, true, true)$$,
    '23514',
    NULL,
    'Risk assessment rejects is_confirmed_diagnosis = true'
);

-- 8. audit_logs is append-only
INSERT INTO public.audit_logs (id, actor_type, action, table_name)
VALUES ('99999999-9999-4999-8999-999999999999', 'system', 'test_event', 'complaints');

SELECT throws_ok(
    $$DELETE FROM public.audit_logs WHERE id = '99999999-9999-4999-8999-999999999999'$$,
    '42501',
    NULL,
    'audit_logs rejects DELETE mutations'
);

-- 9. Citizen B cannot see Citizen A's complaint under RLS
SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claims', '{"sub":"bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb","role":"authenticated"}', true);

SELECT is(
    (SELECT count(*)::integer FROM public.complaints WHERE id = 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee'),
    0,
    'Citizen B cannot read Citizen A complaint'
);

-- 10. Citizen cannot elevate own role
SELECT throws_ok(
    $$UPDATE public.profiles SET role = 'admin' WHERE id = 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb'$$,
    '42501',
    NULL,
    'Citizen cannot elevate own role'
);

-- 11. Citizen A CAN read own complaint
SELECT set_config('request.jwt.claims', '{"sub":"aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa","role":"authenticated"}', true);

SELECT is(
    (SELECT count(*)::integer FROM public.complaints WHERE id = 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee'),
    1,
    'Citizen A can read own complaint'
);

-- 12. Officer in Dept 12 CANNOT read Dept 10 complaint
SELECT set_config('request.jwt.claims', '{"sub":"dddddddd-dddd-4ddd-8ddd-dddddddddddd","role":"authenticated"}', true);

SELECT is(
    (SELECT count(*)::integer FROM public.complaints WHERE id = 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee'),
    0,
    'Department 12 officer cannot read Department 10 complaint'
);

-- 13. Officer in Dept 10 (assigned Ward 01) CAN read Dept 10 Ward 01 complaint
SELECT set_config('request.jwt.claims', '{"sub":"cccccccc-cccc-4ccc-8ccc-cccccccccccc","role":"authenticated"}', true);

SELECT is(
    (SELECT count(*)::integer FROM public.complaints WHERE id = 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee'),
    1,
    'Authorized Department 10 Ward 01 officer can read complaint'
);

SELECT * FROM finish();
ROLLBACK;
