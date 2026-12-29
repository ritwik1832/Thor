-- ============================================================================
-- PRAJAVOICE 360 — Phase 2 Migration 0001: Extensions, Private Schema & Helpers
-- ============================================================================
-- Notes:
-- - Extensions are installed in the dedicated `extensions` schema (Supabase
--   Security Advisor best practice; avoids polluting `public`).
-- - `app_private` holds internal authorization helper functions and is NOT
--   exposed via PostgREST (`api.schemas`).
-- - All trigger/helper functions lock `search_path` explicitly.
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS extensions;
CREATE SCHEMA IF NOT EXISTS app_private;

CREATE EXTENSION IF NOT EXISTS pgcrypto WITH SCHEMA extensions;
CREATE EXTENSION IF NOT EXISTS postgis WITH SCHEMA extensions;
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;

-- Restrict default access on app_private
REVOKE ALL ON SCHEMA app_private FROM PUBLIC;
GRANT USAGE ON SCHEMA app_private TO authenticated, service_role;

-- ----------------------------------------------------------------------------
-- Generic updated_at trigger function
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
    NEW.updated_at := timezone('utc', now());
    RETURN NEW;
END;
$$;

-- ----------------------------------------------------------------------------
-- Append-only guard for immutable audit logs
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.prevent_audit_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
    RAISE EXCEPTION 'audit_logs is append-only: % operations are forbidden', TG_OP
        USING ERRCODE = '42501';
END;
$$;

-- ----------------------------------------------------------------------------
-- Readable reference code generator (e.g. PV-2026-8F4A9C12)
-- Uses extensions.gen_random_bytes for collision resistance.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.generate_reference_code(p_prefix text)
RETURNS text
LANGUAGE sql
VOLATILE
SET search_path = ''
AS $$
    SELECT upper(p_prefix)
        || '-' || to_char(timezone('utc', now()), 'YYYY')
        || '-' || upper(substring(encode(extensions.gen_random_bytes(5), 'hex') FROM 1 FOR 8));
$$;
