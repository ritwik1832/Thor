-- ============================================================================
-- PRAJAVOICE 360 — Phase 2 Migration 0004: Private Evidence Storage Bucket
-- ============================================================================
-- Bucket: `complaint-evidence` (PRIVATE — never public by default)
-- Path convention:
--   <citizen_uuid>/<complaint_uuid>/<stage>/<filename>
--   where <stage> IN ('before', 'after', 'supporting', 'inspection')
--
-- Allowed MIME types: image/jpeg, image/png, image/webp, application/pdf
-- Max file size: 10 MiB (10,485,760 bytes)
--
-- Note: Raw voice recordings are NOT stored in this bucket by default.
-- ============================================================================

INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
    'complaint-evidence',
    'complaint-evidence',
    false,
    10485760,
    ARRAY['image/jpeg', 'image/png', 'image/webp', 'application/pdf']
)
ON CONFLICT (id) DO UPDATE SET
    public = false,
    file_size_limit = EXCLUDED.file_size_limit,
    allowed_mime_types = EXCLUDED.allowed_mime_types;

-- Helper expression guard: safe UUID parsing for storage path segments
CREATE OR REPLACE FUNCTION app_private.try_parse_uuid(p_text text)
RETURNS uuid
LANGUAGE plpgsql
IMMUTABLE
SET search_path = ''
AS $$
BEGIN
    RETURN p_text::uuid;
EXCEPTION WHEN invalid_text_representation THEN
    RETURN NULL;
END;
$$;

REVOKE ALL ON FUNCTION app_private.try_parse_uuid(text) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION app_private.try_parse_uuid(text) TO authenticated, service_role;

-- Citizens view own complaint evidence; officers view authorized complaints; admins view all
CREATE POLICY evidence_storage_select ON storage.objects
    FOR SELECT TO authenticated
    USING (
        bucket_id = 'complaint-evidence'
        AND (
            app_private.is_admin()
            OR (
                (storage.foldername(name))[1] = (SELECT auth.uid())::text
                AND app_private.citizen_owns_complaint(
                    app_private.try_parse_uuid((storage.foldername(name))[2])
                )
            )
            OR app_private.officer_can_access_complaint(
                app_private.try_parse_uuid((storage.foldername(name))[2])
            )
        )
    );

-- Citizens upload before/supporting photos to their own complaint path;
-- Officers upload after/inspection photos for authorized complaints.
CREATE POLICY evidence_storage_insert ON storage.objects
    FOR INSERT TO authenticated
    WITH CHECK (
        bucket_id = 'complaint-evidence'
        AND (storage.foldername(name))[3] IN ('before', 'after', 'supporting', 'inspection')
        AND (
            app_private.is_admin()
            OR (
                (storage.foldername(name))[1] = (SELECT auth.uid())::text
                AND (storage.foldername(name))[3] IN ('before', 'supporting')
                AND app_private.citizen_owns_complaint(
                    app_private.try_parse_uuid((storage.foldername(name))[2])
                )
            )
            OR (
                (storage.foldername(name))[3] IN ('after', 'inspection')
                AND app_private.officer_can_access_complaint(
                    app_private.try_parse_uuid((storage.foldername(name))[2])
                )
            )
        )
    );

-- Only admins may delete evidence objects (preserves evidentiary integrity)
CREATE POLICY evidence_storage_admin_delete ON storage.objects
    FOR DELETE TO authenticated
    USING (
        bucket_id = 'complaint-evidence'
        AND app_private.is_admin()
    );
