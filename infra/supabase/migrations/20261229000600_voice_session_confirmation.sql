-- ============================================================================
-- PRAJAVOICE 360 — Phase 4 Migration 0006: Voice Session Confirmation & Timing
-- ============================================================================
-- Extends `public.voice_sessions` without breaking Phase 2 schema:
-- - Tracks explicit session timing (`started_at`, `ended_at`).
-- - Tracks explicit citizen confirmation (`transcript_confirmed`, `confirmed_at`).
-- - Enforces at the DB level that NO transcript may be stored without BOTH
--   explicit consent AND citizen confirmation.
-- - Raw audio remains disabled by default (`raw_audio_retained = false`).
-- ============================================================================

ALTER TABLE public.voice_sessions
    ADD COLUMN IF NOT EXISTS started_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    ADD COLUMN IF NOT EXISTS ended_at timestamptz,
    ADD COLUMN IF NOT EXISTS transcript_confirmed boolean NOT NULL DEFAULT false,
    ADD COLUMN IF NOT EXISTS confirmed_at timestamptz;

ALTER TABLE public.voice_sessions
    DROP CONSTRAINT IF EXISTS chk_voice_transcript_requires_consent;

ALTER TABLE public.voice_sessions
    ADD CONSTRAINT chk_voice_transcript_requires_consent_and_confirmation CHECK (
        transcript_text IS NULL
        OR (transcript_consent_given = true AND transcript_confirmed = true)
    );

ALTER TABLE public.voice_sessions
    ADD CONSTRAINT chk_voice_confirmed_timestamp CHECK (
        transcript_confirmed = false OR confirmed_at IS NOT NULL
    );

ALTER TABLE public.voice_sessions
    ADD CONSTRAINT chk_voice_no_permanent_raw_audio CHECK (
        raw_audio_retained = false OR audio_retention_expires_at IS NOT NULL
    );
