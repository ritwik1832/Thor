-- ============================================================================
-- PRAJAVOICE 360 — Phase 10 Migration 0012: THOR Model Lab
-- ============================================================================
-- Security invariants:
-- 1. Zero API keys or model credentials stored in PostgreSQL.
-- 2. Administrator-only write access for registry, training jobs, deployments.
-- 3. Zero unrestricted `USING (true)` or `WITH CHECK (true)` RLS policies.
-- 4. Raw sensitive citizen examples must NOT be placed in exposed tables.
-- ============================================================================

CREATE TABLE IF NOT EXISTS public.dataset_versions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_name text NOT NULL,
    version text NOT NULL,
    task text NOT NULL,
    example_count integer NOT NULL DEFAULT 0 CHECK (example_count >= 0),
    sha256_hash text NOT NULL,
    split_seed integer NOT NULL DEFAULT 42,
    language_counts jsonb NOT NULL DEFAULT '{}'::jsonb,
    category_counts jsonb NOT NULL DEFAULT '{}'::jsonb,
    split_counts jsonb NOT NULL DEFAULT '{}'::jsonb,
    is_synthetic boolean NOT NULL DEFAULT true,
    is_pii_redacted boolean NOT NULL DEFAULT true CHECK (is_pii_redacted = true),
    human_reviewed boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT uq_dataset_name_version UNIQUE (dataset_name, version)
);

CREATE TABLE IF NOT EXISTS public.dataset_examples (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_version_id uuid NOT NULL REFERENCES public.dataset_versions(id) ON DELETE CASCADE,
    example_key text NOT NULL,
    split text NOT NULL CHECK (split IN ('train', 'validation', 'test')),
    task text NOT NULL,
    language text NOT NULL CHECK (language IN ('te', 'en', 'mixed')),
    category text NOT NULL,
    input_text text NOT NULL,
    expected_output jsonb NOT NULL,
    label_source text NOT NULL,
    human_validated boolean NOT NULL DEFAULT false,
    consent_status text NOT NULL DEFAULT 'synthetic'
        CHECK (consent_status IN ('synthetic', 'consented_anonymized')),
    group_key text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT uq_dataset_example_key UNIQUE (dataset_version_id, example_key)
);

CREATE TABLE IF NOT EXISTS public.model_registry (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    model_key text NOT NULL UNIQUE,
    model_name text NOT NULL,
    provider text NOT NULL,
    model_version text NOT NULL,
    base_model text,
    tuned_model_id text,
    dataset_version text,
    experiment_id text,
    evaluation_scores jsonb NOT NULL DEFAULT '{}'::jsonb,
    approval_status text NOT NULL DEFAULT 'BASELINE'
        CHECK (approval_status IN (
            'BASELINE',
            'EXPERIMENTAL',
            'EVALUATED',
            'APPROVED',
            'ACTIVE',
            'REJECTED',
            'ROLLED_BACK'
        )),
    deployment_status text NOT NULL DEFAULT 'inactive'
        CHECK (deployment_status IN ('active', 'inactive', 'shadow', 'rolled_back')),
    fine_tuning_available boolean NOT NULL DEFAULT false,
    known_limitations text[] NOT NULL DEFAULT '{}'::text[],
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE TABLE IF NOT EXISTS public.model_experiments (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    experiment_key text NOT NULL UNIQUE,
    task text NOT NULL,
    model_key text NOT NULL,
    dataset_version text NOT NULL,
    prompt_version text,
    parameters jsonb NOT NULL DEFAULT '{}'::jsonb,
    metrics jsonb NOT NULL DEFAULT '{}'::jsonb,
    notes text,
    created_by uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE TABLE IF NOT EXISTS public.evaluation_runs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    run_key text NOT NULL UNIQUE,
    dataset_version text NOT NULL,
    model_key text NOT NULL,
    status text NOT NULL DEFAULT 'completed' CHECK (status IN ('queued', 'running', 'completed', 'failed')),
    overall_summary jsonb NOT NULL DEFAULT '{}'::jsonb,
    is_mocked_provider boolean NOT NULL DEFAULT false,
    triggered_by uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE TABLE IF NOT EXISTS public.evaluation_results (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    evaluation_run_id uuid NOT NULL REFERENCES public.evaluation_runs(id) ON DELETE CASCADE,
    task text NOT NULL,
    language text NOT NULL CHECK (language IN ('te', 'en', 'mixed', 'all')),
    metrics jsonb NOT NULL DEFAULT '{}'::jsonb,
    sample_count integer NOT NULL CHECK (sample_count >= 0),
    failures jsonb NOT NULL DEFAULT '[]'::jsonb,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE TABLE IF NOT EXISTS public.training_jobs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    job_key text NOT NULL UNIQUE,
    provider text NOT NULL,
    base_model text NOT NULL,
    dataset_version text NOT NULL,
    training_uri text,
    validation_uri text,
    dry_run boolean NOT NULL DEFAULT true,
    status text NOT NULL DEFAULT 'dry_run_validated'
        CHECK (status IN (
            'dry_run_validated',
            'blocked_by_safety_gate',
            'submitted',
            'running',
            'succeeded',
            'failed',
            'cancelled'
        )),
    safety_gate_passed boolean NOT NULL DEFAULT false,
    provider_job_id text,
    error_message text,
    submitted_by uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE TABLE IF NOT EXISTS public.model_deployments (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    model_key text NOT NULL,
    action text NOT NULL CHECK (action IN ('approved', 'activated', 'rolled_back', 'rejected')),
    previous_model_key text,
    actor_profile_id uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    notes text NOT NULL DEFAULT '',
    occurred_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

ALTER TABLE public.dataset_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.dataset_examples ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.model_registry ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.model_experiments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.evaluation_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.evaluation_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.training_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.model_deployments ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.dataset_versions FROM anon, authenticated;
REVOKE ALL ON TABLE public.dataset_examples FROM anon, authenticated;
REVOKE ALL ON TABLE public.model_registry FROM anon, authenticated;
REVOKE ALL ON TABLE public.model_experiments FROM anon, authenticated;
REVOKE ALL ON TABLE public.evaluation_runs FROM anon, authenticated;
REVOKE ALL ON TABLE public.evaluation_results FROM anon, authenticated;
REVOKE ALL ON TABLE public.training_jobs FROM anon, authenticated;
REVOKE ALL ON TABLE public.model_deployments FROM anon, authenticated;

GRANT SELECT, INSERT, UPDATE ON TABLE public.dataset_versions TO authenticated;
GRANT SELECT, INSERT ON TABLE public.dataset_examples TO authenticated;
GRANT SELECT, INSERT, UPDATE ON TABLE public.model_registry TO authenticated;
GRANT SELECT, INSERT ON TABLE public.model_experiments TO authenticated;
GRANT SELECT, INSERT ON TABLE public.evaluation_runs TO authenticated;
GRANT SELECT, INSERT ON TABLE public.evaluation_results TO authenticated;
GRANT SELECT, INSERT, UPDATE ON TABLE public.training_jobs TO authenticated;
GRANT SELECT, INSERT ON TABLE public.model_deployments TO authenticated;

DO $$
DECLARE
    tbl text;
BEGIN
    FOREACH tbl IN ARRAY ARRAY[
        'dataset_versions',
        'dataset_examples',
        'model_registry',
        'model_experiments',
        'evaluation_runs',
        'evaluation_results',
        'training_jobs',
        'model_deployments'
    ]
    LOOP
        EXECUTE format(
            'CREATE POLICY %I_admin_select ON public.%I FOR SELECT TO authenticated '
            'USING (app_private.is_admin());',
            tbl, tbl
        );
        EXECUTE format(
            'CREATE POLICY %I_admin_insert ON public.%I FOR INSERT TO authenticated '
            'WITH CHECK (app_private.is_admin());',
            tbl, tbl
        );
    END LOOP;
END;
$$;

CREATE POLICY model_registry_admin_update
    ON public.model_registry FOR UPDATE TO authenticated
    USING (app_private.is_admin()) WITH CHECK (app_private.is_admin());

CREATE POLICY training_jobs_admin_update
    ON public.training_jobs FOR UPDATE TO authenticated
    USING (app_private.is_admin()) WITH CHECK (app_private.is_admin());

CREATE POLICY dataset_versions_admin_update
    ON public.dataset_versions FOR UPDATE TO authenticated
    USING (app_private.is_admin()) WITH CHECK (app_private.is_admin());
