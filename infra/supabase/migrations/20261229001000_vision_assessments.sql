-- ============================================================================
-- PRAJAVOICE 360 — Phase 8 Migration 0010: Multimodal Vision Assessments
-- ============================================================================
-- Safety & privacy invariants:
-- 1. Photos are strictly OPTIONAL for citizen complaints.
-- 2. EXIF metadata (including embedded GPS) is stripped before storage.
-- 3. Model confidence is explicitly labeled `estimated_model_score`
--    (uncalibrated), never presented as a scientific probability.
-- 4. Vision outputs never represent medical diagnoses or outbreak declarations.
-- 5. Zero unrestricted `USING (true)` or `WITH CHECK (true)` RLS policies.
-- ============================================================================

CREATE TABLE IF NOT EXISTS public.vision_assessments (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id uuid REFERENCES public.complaints(id) ON DELETE CASCADE,
    evidence_file_id uuid REFERENCES public.evidence_files(id) ON DELETE SET NULL,
    owner_profile_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    storage_object_key text,
    safe_mime_type text NOT NULL CHECK (safe_mime_type IN ('image/jpeg', 'image/png', 'image/webp')),
    sanitized_sha256 text NOT NULL,
    width_px integer NOT NULL CHECK (width_px > 0),
    height_px integer NOT NULL CHECK (height_px > 0),
    sanitized_size_bytes integer NOT NULL CHECK (sanitized_size_bytes > 0),
    exif_stripped boolean NOT NULL DEFAULT true CHECK (exif_stripped = true),
    detected_categories text[] NOT NULL DEFAULT '{}'::text[],
    observations jsonb NOT NULL DEFAULT '[]'::jsonb,
    limitations jsonb NOT NULL DEFAULT '[]'::jsonb,
    environmental_signals jsonb NOT NULL DEFAULT '[]'::jsonb,
    overall_score numeric(4,3) CHECK (
        overall_score IS NULL OR (overall_score >= 0 AND overall_score <= 1)
    ),
    confidence_label text NOT NULL DEFAULT 'estimated_model_score'
        CHECK (confidence_label = 'estimated_model_score'),
    model_identifier text NOT NULL,
    lighting_condition text NOT NULL DEFAULT 'unknown'
        CHECK (lighting_condition IN ('daylight', 'low_light', 'night', 'unknown')),
    inspection_recommended boolean NOT NULL DEFAULT true,
    human_review_required boolean NOT NULL DEFAULT true CHECK (human_review_required = true),
    is_medical_diagnosis boolean NOT NULL DEFAULT false CHECK (is_medical_diagnosis = false),
    declares_outbreak boolean NOT NULL DEFAULT false CHECK (declares_outbreak = false),
    review_status text NOT NULL DEFAULT 'pending_review'
        CHECK (review_status IN ('pending_review', 'confirmed', 'dismissed', 'needs_reinspection')),
    reviewed_by uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    reviewed_at timestamptz,
    review_notes text,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS idx_vision_assessments_complaint
    ON public.vision_assessments (complaint_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_vision_assessments_owner
    ON public.vision_assessments (owner_profile_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_vision_assessments_review
    ON public.vision_assessments (review_status, created_at DESC);

ALTER TABLE public.vision_assessments ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.vision_assessments FROM anon, authenticated;
GRANT SELECT, INSERT ON TABLE public.vision_assessments TO authenticated;
GRANT UPDATE ON TABLE public.vision_assessments TO authenticated;

CREATE POLICY vision_assessments_select_owner_or_staff
    ON public.vision_assessments
    FOR SELECT
    TO authenticated
    USING (
        owner_profile_id = (SELECT auth.uid())
        OR app_private.is_active_officer()
        OR app_private.is_admin()
    );

CREATE POLICY vision_assessments_insert_owner
    ON public.vision_assessments
    FOR INSERT
    TO authenticated
    WITH CHECK (
        owner_profile_id = (SELECT auth.uid())
        AND exif_stripped = true
        AND human_review_required = true
        AND is_medical_diagnosis = false
        AND declares_outbreak = false
    );

CREATE POLICY vision_assessments_update_staff
    ON public.vision_assessments
    FOR UPDATE
    TO authenticated
    USING (app_private.is_active_officer() OR app_private.is_admin())
    WITH CHECK (app_private.is_active_officer() OR app_private.is_admin());
