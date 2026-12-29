-- ============================================================================
-- PRAJAVOICE 360 — Migration 0008: GOVCONNECT 360 Mock Simulation Fields
-- ============================================================================
-- Adds simulation metadata columns to `public.external_complaint_links`
-- without modifying existing Phase 2–5 tables or breaking constraints.
-- Zero API secrets are stored in the database.
-- ============================================================================

ALTER TABLE public.external_complaint_links
    ADD COLUMN IF NOT EXISTS simulation_scenario text,
    ADD COLUMN IF NOT EXISTS simulation_metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    ADD COLUMN IF NOT EXISTS provider_reference_id text;

CREATE INDEX IF NOT EXISTS idx_external_links_provider_ref
    ON public.external_complaint_links (provider_reference_id)
    WHERE provider_reference_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_external_links_simulated
    ON public.external_complaint_links (is_simulated, submission_status);

ALTER TABLE public.external_status_events
    DROP CONSTRAINT IF EXISTS external_status_events_event_source_check;

ALTER TABLE public.external_status_events
    ADD CONSTRAINT external_status_events_event_source_check
    CHECK (event_source IN (
        'official_webhook',
        'official_poll',
        'citizen_manual',
        'officer_manual',
        'sandbox_event',
        'mock_progression'
    ));
