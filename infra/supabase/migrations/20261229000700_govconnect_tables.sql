-- ============================================================================
-- PRAJAVOICE 360 — Phase 5 Migration 0007: GOVCONNECT 360 Integration Tables
-- ============================================================================
-- Creates 5 tables for authorized external government portal integrations,
-- explicit citizen submission consent, idempotency-protected attempts, and
-- verified external status tracking.
--
-- Security rules:
-- - NO API keys or government portal passwords are ever stored here.
-- - RLS enabled on EVERY table; ZERO unrestricted USING (true) policies.
-- - Citizens may only read/manage their own consents & external links.
-- - Officers may only read external links for authorized complaints.
-- ============================================================================

CREATE TABLE public.government_portals (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    code text NOT NULL UNIQUE CHECK (code ~ '^[a-z0-9]+(?:_[a-z0-9]+)*$'),
    name_en text NOT NULL,
    name_te text,
    official_url text NOT NULL,
    domain_description text,
    supported_department_codes integer[] NOT NULL DEFAULT '{}'::integer[],
    supported_categories text[] NOT NULL DEFAULT '{}'::text[],
    integration_mode text NOT NULL DEFAULT 'assisted_portal'
        CHECK (integration_mode IN ('official_api', 'assisted_portal', 'sandbox')),
    readiness_status text NOT NULL DEFAULT 'not_configured'
        CHECK (readiness_status IN ('connected', 'not_configured', 'assisted_only', 'sandbox_only', 'disabled')),
    supports_status_lookup boolean NOT NULL DEFAULT false,
    supports_webhooks boolean NOT NULL DEFAULT false,
    auth_type text NOT NULL DEFAULT 'none',
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE TABLE public.citizen_submission_consents (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id uuid NOT NULL REFERENCES public.complaints(id) ON DELETE CASCADE,
    citizen_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE RESTRICT,
    portal_id uuid NOT NULL REFERENCES public.government_portals(id) ON DELETE RESTRICT,
    consent_given boolean NOT NULL,
    consent_scope text NOT NULL DEFAULT 'external_grievance_submission',
    consent_text_version text NOT NULL DEFAULT 'v1',
    transcript_snapshot_hash text,
    consented_at timestamptz,
    revoked_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT chk_consent_timestamp_when_given CHECK (
        consent_given = false OR consented_at IS NOT NULL
    )
);

CREATE INDEX idx_citizen_consents_complaint ON public.citizen_submission_consents (complaint_id);
CREATE INDEX idx_citizen_consents_citizen ON public.citizen_submission_consents (citizen_id);

CREATE TABLE public.external_complaint_links (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id uuid NOT NULL REFERENCES public.complaints(id) ON DELETE CASCADE,
    portal_id uuid NOT NULL REFERENCES public.government_portals(id) ON DELETE RESTRICT,
    consent_id uuid REFERENCES public.citizen_submission_consents(id) ON DELETE SET NULL,
    external_reference_id text,
    submission_mode text NOT NULL
        CHECK (submission_mode IN ('official_api', 'assisted_portal', 'sandbox')),
    submission_status text NOT NULL DEFAULT 'prepared'
        CHECK (submission_status IN (
            'prepared',
            'awaiting_authorization',
            'awaiting_citizen_action',
            'submitted',
            'status_synchronized',
            'manual_verification_required',
            'failed',
            'cancelled'
        )),
    external_status text,
    external_remarks text,
    response_source text,
    verification_status text NOT NULL DEFAULT 'unverified'
        CHECK (verification_status IN (
            'unverified',
            'simulated_demo',
            'citizen_provided',
            'manually_verified',
            'official_api_confirmed'
        )),
    is_simulated boolean NOT NULL DEFAULT false,
    submitted_at timestamptz,
    last_synced_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT uq_portal_external_ref UNIQUE (portal_id, external_reference_id),
    CONSTRAINT chk_simulated_flag_consistency CHECK (
        submission_mode <> 'sandbox' OR (is_simulated = true AND verification_status = 'simulated_demo')
    )
);

CREATE INDEX idx_external_links_complaint ON public.external_complaint_links (complaint_id);
CREATE INDEX idx_external_links_status ON public.external_complaint_links (submission_status);

CREATE TABLE public.external_submission_attempts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    link_id uuid NOT NULL REFERENCES public.external_complaint_links(id) ON DELETE CASCADE,
    idempotency_key text NOT NULL UNIQUE,
    attempt_number integer NOT NULL CHECK (attempt_number > 0),
    status text NOT NULL CHECK (status IN ('pending', 'succeeded', 'failed', 'rejected')),
    request_payload_sanitized jsonb NOT NULL DEFAULT '{}'::jsonb,
    response_summary jsonb NOT NULL DEFAULT '{}'::jsonb,
    error_code text,
    error_message text,
    is_simulated boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX idx_submission_attempts_link ON public.external_submission_attempts (link_id);

CREATE TABLE public.external_status_events (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    link_id uuid NOT NULL REFERENCES public.external_complaint_links(id) ON DELETE CASCADE,
    event_source text NOT NULL
        CHECK (event_source IN ('official_webhook', 'official_poll', 'citizen_manual', 'officer_manual', 'sandbox_event')),
    external_status text NOT NULL,
    remarks text,
    signature_verified boolean NOT NULL DEFAULT false,
    is_simulated boolean NOT NULL DEFAULT false,
    event_timestamp timestamptz NOT NULL DEFAULT timezone('utc', now()),
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX idx_external_status_events_link_time
    ON public.external_status_events (link_id, event_timestamp DESC);

-- Enable RLS on all 5 tables
ALTER TABLE public.government_portals ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.citizen_submission_consents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.external_complaint_links ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.external_submission_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.external_status_events ENABLE ROW LEVEL SECURITY;

-- Explicit least-privilege grants
REVOKE ALL ON public.government_portals,
    public.citizen_submission_consents,
    public.external_complaint_links,
    public.external_submission_attempts,
    public.external_status_events
FROM PUBLIC, anon, authenticated;

GRANT SELECT ON public.government_portals TO anon, authenticated;
GRANT SELECT, INSERT, UPDATE ON public.citizen_submission_consents TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.external_complaint_links TO authenticated;
GRANT SELECT ON public.external_submission_attempts, public.external_status_events TO authenticated;
GRANT ALL ON public.government_portals,
    public.citizen_submission_consents,
    public.external_complaint_links,
    public.external_submission_attempts,
    public.external_status_events
TO service_role;

-- RLS Policies
CREATE POLICY gov_portals_read_active ON public.government_portals
    FOR SELECT TO anon, authenticated
    USING (is_active = true OR app_private.is_admin());

CREATE POLICY gov_portals_admin_manage ON public.government_portals
    FOR ALL TO authenticated
    USING (app_private.is_admin())
    WITH CHECK (app_private.is_admin());

CREATE POLICY consents_select_own_or_admin ON public.citizen_submission_consents
    FOR SELECT TO authenticated
    USING (
        citizen_id = (SELECT auth.uid())
        OR app_private.is_admin()
        OR app_private.officer_can_access_complaint(complaint_id)
    );

CREATE POLICY consents_insert_citizen_self ON public.citizen_submission_consents
    FOR INSERT TO authenticated
    WITH CHECK (
        citizen_id = (SELECT auth.uid())
        AND app_private.citizen_owns_complaint(complaint_id)
    );

CREATE POLICY consents_update_citizen_self ON public.citizen_submission_consents
    FOR UPDATE TO authenticated
    USING (citizen_id = (SELECT auth.uid()))
    WITH CHECK (citizen_id = (SELECT auth.uid()));

CREATE POLICY ext_links_select_authorized ON public.external_complaint_links
    FOR SELECT TO authenticated
    USING (
        app_private.citizen_owns_complaint(complaint_id)
        OR app_private.is_admin()
        OR app_private.officer_can_access_complaint(complaint_id)
    );

CREATE POLICY ext_links_insert_authorized ON public.external_complaint_links
    FOR INSERT TO authenticated
    WITH CHECK (
        app_private.citizen_owns_complaint(complaint_id)
        OR app_private.is_admin()
        OR app_private.officer_can_access_complaint(complaint_id)
    );

CREATE POLICY ext_links_update_authorized ON public.external_complaint_links
    FOR UPDATE TO authenticated
    USING (
        app_private.citizen_owns_complaint(complaint_id)
        OR app_private.is_admin()
        OR app_private.officer_can_access_complaint(complaint_id)
    )
    WITH CHECK (
        app_private.citizen_owns_complaint(complaint_id)
        OR app_private.is_admin()
        OR app_private.officer_can_access_complaint(complaint_id)
    );

CREATE POLICY ext_attempts_select_authorized ON public.external_submission_attempts
    FOR SELECT TO authenticated
    USING (
        EXISTS (
            SELECT 1
            FROM public.external_complaint_links l
            WHERE l.id = link_id
              AND (
                  app_private.citizen_owns_complaint(l.complaint_id)
                  OR app_private.is_admin()
                  OR app_private.officer_can_access_complaint(l.complaint_id)
              )
        )
    );

CREATE POLICY ext_events_select_authorized ON public.external_status_events
    FOR SELECT TO authenticated
    USING (
        EXISTS (
            SELECT 1
            FROM public.external_complaint_links l
            WHERE l.id = link_id
              AND (
                  app_private.citizen_owns_complaint(l.complaint_id)
                  OR app_private.is_admin()
                  OR app_private.officer_can_access_complaint(l.complaint_id)
              )
        )
    );

-- updated_at triggers
DO $$
DECLARE
    v_table text;
BEGIN
    FOREACH v_table IN ARRAY ARRAY[
        'government_portals',
        'citizen_submission_consents',
        'external_complaint_links',
        'external_submission_attempts',
        'external_status_events'
    ]
    LOOP
        EXECUTE format(
            'CREATE TRIGGER trg_%I_updated_at BEFORE UPDATE ON public.%I '
            'FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();',
            v_table,
            v_table
        );
    END LOOP;
END;
$$;

-- Honest reference portal registry (NONE falsely marked 'connected'!)
INSERT INTO public.government_portals (
    code, name_en, name_te, official_url, domain_description,
    supported_department_codes, supported_categories,
    integration_mode, readiness_status, supports_status_lookup, supports_webhooks, auth_type
)
VALUES
    (
        'puramithra',
        'Puramithra (AP Municipal Administration)',
        'పురమిత్ర (పురపాలక పరిపాలన)',
        'https://emunicipal.ap.gov.in/',
        'Urban civic grievances for Municipal Administration & Urban Development.',
        ARRAY[10],
        ARRAY['garbage-collection','drainage','sewage','road-damage','streetlights','drinking-water','sanitation'],
        'assisted_portal',
        'assisted_only',
        false,
        false,
        'citizen_portal_login'
    ),
    (
        'meekosam',
        'MeeKosam / PGRS',
        'మీకోసం / ప్రజా ఫిర్యాదుల పరిష్కార వేదిక',
        'https://meekosam.ap.gov.in/',
        'Andhra Pradesh public grievance redressal covering rural & panchayat services.',
        ARRAY[12, 10],
        ARRAY['road-damage','drinking-water','sanitation','drainage','garbage-collection','streetlights'],
        'assisted_portal',
        'assisted_only',
        false,
        false,
        'citizen_portal_login'
    ),
    (
        'cpgrams',
        'CPGRAMS',
        'కేంద్ర ప్రజా ఫిర్యాదుల వేదిక (CPGRAMS)',
        'https://pgportal.gov.in/',
        'Eligible Central Government and public-authority grievances.',
        ARRAY[10, 12, 25],
        ARRAY['public-health-inspection','sanitation','drinking-water','road-damage'],
        'assisted_portal',
        'assisted_only',
        false,
        false,
        'citizen_portal_login'
    ),
    (
        'health_department',
        'Authorized Health Department Channel',
        'ప్రజారోగ్య శాఖ అధికారి ఛానల్',
        'https://emunicipal.ap.gov.in/',
        'Placeholder adapter for authorized public-health department complaint APIs.',
        ARRAY[25],
        ARRAY['stagnant-water','sanitation','public-health-inspection','sewage'],
        'official_api',
        'not_configured',
        false,
        false,
        'api_key_pending'
    ),
    (
        'sandbox',
        'GOVCONNECT Sandbox Simulator',
        'GOVCONNECT శాండ్‌బాక్స్ సిమ్యులేటర్',
        'https://sandbox.invalid/govconnect',
        'SIMULATED DEMO ONLY — never submits real complaints to government portals.',
        ARRAY[10, 12, 25],
        ARRAY['garbage-collection','drainage','sewage','road-damage','streetlights','drinking-water','stagnant-water','sanitation','public-health-inspection'],
        'sandbox',
        'sandbox_only',
        true,
        true,
        'none'
    )
ON CONFLICT (code) DO UPDATE SET
    official_url = EXCLUDED.official_url,
    integration_mode = EXCLUDED.integration_mode,
    readiness_status = EXCLUDED.readiness_status,
    supported_department_codes = EXCLUDED.supported_department_codes,
    supported_categories = EXCLUDED.supported_categories;
