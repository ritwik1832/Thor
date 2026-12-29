-- ============================================================================
-- PRAJAVOICE 360 — Forward Migration: Split Public Catalog RLS Policies
-- ============================================================================
-- Fixes HTTP 401 (SQLSTATE 42501: permission denied for function is_admin) on
-- anonymous reads of public reference catalogs:
--   - public.departments
--   - public.service_catalog
--   - public.government_portals
--
-- Root cause:
--   Previous SELECT policies targeted `TO anon, authenticated` with
--   `USING (is_active = true OR app_private.is_admin())`. Because `anon`
--   intentionally lacks USAGE on `app_private` and EXECUTE on `is_admin()`,
--   PostgreSQL rejected anonymous SELECTs before evaluating `is_active = true`.
--
-- Fix (least-privilege):
--   - Keep `app_private` and `app_private.is_admin()` completely revoked from `anon`.
--   - Allow `anon` to SELECT active rows ONLY (`USING (is_active = true)`).
--   - Allow `authenticated` (citizens, officers, admins) to SELECT active rows,
--     and allow admins to also view inactive rows (`is_active = true OR app_private.is_admin()`).
--   - Leave all admin write policies (`*_admin_manage`) strictly untouched.
--   - Leave RLS enabled on every table; zero existing data modified or deleted.
-- ============================================================================

-- 1. public.departments
DROP POLICY IF EXISTS departments_read_active ON public.departments;
DROP POLICY IF EXISTS departments_read_active_anon ON public.departments;
DROP POLICY IF EXISTS departments_read_active_authenticated ON public.departments;

CREATE POLICY departments_read_active_anon ON public.departments
    FOR SELECT TO anon
    USING (is_active = true);

CREATE POLICY departments_read_active_authenticated ON public.departments
    FOR SELECT TO authenticated
    USING (is_active = true OR app_private.is_admin());

-- 2. public.service_catalog
DROP POLICY IF EXISTS service_catalog_read_active ON public.service_catalog;
DROP POLICY IF EXISTS service_catalog_read_active_anon ON public.service_catalog;
DROP POLICY IF EXISTS service_catalog_read_active_authenticated ON public.service_catalog;

CREATE POLICY service_catalog_read_active_anon ON public.service_catalog
    FOR SELECT TO anon
    USING (is_active = true);

CREATE POLICY service_catalog_read_active_authenticated ON public.service_catalog
    FOR SELECT TO authenticated
    USING (is_active = true OR app_private.is_admin());

-- 3. public.government_portals
DROP POLICY IF EXISTS gov_portals_read_active ON public.government_portals;
DROP POLICY IF EXISTS gov_portals_read_active_anon ON public.government_portals;
DROP POLICY IF EXISTS gov_portals_read_active_authenticated ON public.government_portals;

CREATE POLICY gov_portals_read_active_anon ON public.government_portals
    FOR SELECT TO anon
    USING (is_active = true);

CREATE POLICY gov_portals_read_active_authenticated ON public.government_portals
    FOR SELECT TO authenticated
    USING (is_active = true OR app_private.is_admin());
