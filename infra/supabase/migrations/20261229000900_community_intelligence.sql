-- ============================================================================
-- PRAJAVOICE 360 — Phase 7 Migration 0009: Community Intelligence & Geo AI
-- ============================================================================
-- Principles:
-- 1. Reuse existing public.complaints, public.duplicate_links,
--    public.jurisdiction_boundaries, public.risk_assessments tables.
-- 2. Enforce strict privacy: public/aggregated heatmap functions suppress
--    cells with fewer than p_min_reports distinct complaints and never expose
--    citizen PII or exact private coordinates.
-- 3. Never mix simulated demo data (is_simulated = true) with genuine reports.
-- 4. No hardcoded vector(<dim>) column (embedding dimension remains deferred).
-- 5. All SECURITY DEFINER functions lock `search_path = ''`.
-- 6. Zero unrestricted `USING (true)` or `WITH CHECK (true)` RLS policies.
-- ============================================================================

-- 1. Extend public.complaints with location precision & explicit simulation flag
ALTER TABLE public.complaints
    ADD COLUMN IF NOT EXISTS location_precision text NOT NULL DEFAULT 'LOCATION_UNVERIFIED'
        CHECK (location_precision IN (
            'GPS_VERIFIED',
            'ADDRESS_CONFIRMED',
            'LOCALITY_APPROXIMATE',
            'LOCATION_UNVERIFIED'
        )),
    ADD COLUMN IF NOT EXISTS locality_name text,
    ADD COLUMN IF NOT EXISTS ward_label text,
    ADD COLUMN IF NOT EXISTS is_simulated boolean NOT NULL DEFAULT false;

-- Keep legacy is_synthetic records explicitly marked simulated
UPDATE public.complaints
SET is_simulated = true
WHERE is_synthetic = true AND is_simulated = false;

CREATE INDEX IF NOT EXISTS idx_complaints_sim_created
    ON public.complaints (is_simulated, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_complaints_precision
    ON public.complaints (location_precision)
    WHERE location_point IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_complaints_locality
    ON public.complaints (locality_name, is_simulated)
    WHERE locality_name IS NOT NULL;

-- 2. Extend public.duplicate_links to distinguish relationship types
ALTER TABLE public.duplicate_links
    ADD COLUMN IF NOT EXISTS relationship_type text NOT NULL DEFAULT 'related_incident'
        CHECK (relationship_type IN (
            'duplicate_report',
            'related_incident',
            'independent_same_locality'
        )),
    ADD COLUMN IF NOT EXISTS reason text,
    ADD COLUMN IF NOT EXISTS is_simulated boolean NOT NULL DEFAULT false,
    ADD COLUMN IF NOT EXISTS detection_params jsonb NOT NULL DEFAULT '{}'::jsonb;

CREATE INDEX IF NOT EXISTS idx_duplicate_links_review_sim
    ON public.duplicate_links (is_simulated, review_status, similarity_score DESC);

-- 3. Community Analysis Runs (reproducible parameter audit trail)
CREATE TABLE IF NOT EXISTS public.community_analysis_runs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    analysis_type text NOT NULL
        CHECK (analysis_type IN ('full', 'clustering', 'duplicates', 'trends', 'heatmap', 'insights')),
    algorithm_version text NOT NULL DEFAULT '1.0.0',
    projected_crs text NOT NULL DEFAULT 'EPSG:32644',
    parameters jsonb NOT NULL DEFAULT '{}'::jsonb,
    period_start timestamptz NOT NULL,
    period_end timestamptz NOT NULL,
    observation_count integer NOT NULL DEFAULT 0 CHECK (observation_count >= 0),
    cluster_count integer NOT NULL DEFAULT 0 CHECK (cluster_count >= 0),
    duplicate_candidate_count integer NOT NULL DEFAULT 0 CHECK (duplicate_candidate_count >= 0),
    insight_count integer NOT NULL DEFAULT 0 CHECK (insight_count >= 0),
    privacy_min_reports integer NOT NULL DEFAULT 5 CHECK (privacy_min_reports >= 1),
    data_source text NOT NULL DEFAULT 'database'
        CHECK (data_source IN ('database', 'synthetic_demo')),
    is_simulated boolean NOT NULL DEFAULT false,
    triggered_by uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    status text NOT NULL DEFAULT 'completed'
        CHECK (status IN ('queued', 'running', 'completed', 'failed')),
    error_message text,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT chk_analysis_period_valid CHECK (period_end >= period_start)
);

CREATE INDEX IF NOT EXISTS idx_community_analysis_runs_sim_created
    ON public.community_analysis_runs (is_simulated, created_at DESC);

-- 4. Complaint Clusters (versioned, projected metric DBSCAN output)
CREATE TABLE IF NOT EXISTS public.complaint_clusters (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    cluster_key text NOT NULL UNIQUE,
    analysis_run_id uuid REFERENCES public.community_analysis_runs(id) ON DELETE SET NULL,
    algorithm_version text NOT NULL DEFAULT '1.0.0',
    projected_crs text NOT NULL DEFAULT 'EPSG:32644',
    eps_meters double precision NOT NULL CHECK (eps_meters > 0),
    min_samples integer NOT NULL CHECK (min_samples >= 2),
    category text NOT NULL,
    locality_label text,
    jurisdiction_id uuid REFERENCES public.jurisdiction_boundaries(id) ON DELETE SET NULL,
    complaint_count integer NOT NULL CHECK (complaint_count >= 0),
    distinct_report_count integer NOT NULL CHECK (distinct_report_count >= 0),
    centroid_point extensions.geometry(Point, 4326),
    extent_radius_meters double precision CHECK (extent_radius_meters IS NULL OR extent_radius_meters >= 0),
    bbox_geojson jsonb,
    period_start timestamptz NOT NULL,
    period_end timestamptz NOT NULL,
    confidence numeric(4,3) NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    is_recurring boolean NOT NULL DEFAULT false,
    has_health_risk_signal boolean NOT NULL DEFAULT false,
    is_suppressed_for_privacy boolean NOT NULL DEFAULT false,
    data_source text NOT NULL DEFAULT 'database'
        CHECK (data_source IN ('database', 'synthetic_demo')),
    is_simulated boolean NOT NULL DEFAULT false,
    review_status text NOT NULL DEFAULT 'pending_review'
        CHECK (review_status IN ('pending_review', 'confirmed', 'dismissed', 'escalated')),
    reviewed_by uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    reviewed_at timestamptz,
    review_notes text,
    parameters jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT chk_cluster_period_valid CHECK (period_end >= period_start)
);

CREATE INDEX IF NOT EXISTS idx_complaint_clusters_centroid
    ON public.complaint_clusters USING GIST (centroid_point);
CREATE INDEX IF NOT EXISTS idx_complaint_clusters_sim_cat
    ON public.complaint_clusters (is_simulated, category, review_status);
CREATE INDEX IF NOT EXISTS idx_complaint_clusters_jurisdiction
    ON public.complaint_clusters (jurisdiction_id, is_simulated);

-- 5. Cluster-to-Complaint Links (preserves every original complaint intact)
CREATE TABLE IF NOT EXISTS public.cluster_complaint_links (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    cluster_id uuid NOT NULL REFERENCES public.complaint_clusters(id) ON DELETE CASCADE,
    complaint_id uuid NOT NULL REFERENCES public.complaints(id) ON DELETE CASCADE,
    distance_to_centroid_meters double precision CHECK (
        distance_to_centroid_meters IS NULL OR distance_to_centroid_meters >= 0
    ),
    membership_type text NOT NULL DEFAULT 'core'
        CHECK (membership_type IN ('core', 'border')),
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT uq_cluster_complaint UNIQUE (cluster_id, complaint_id)
);

CREATE INDEX IF NOT EXISTS idx_cluster_complaint_links_complaint
    ON public.cluster_complaint_links (complaint_id);

-- 6. Community Insights (explainable, evidence-backed; never diagnoses/declares outbreaks)
CREATE TABLE IF NOT EXISTS public.community_insights (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    analysis_run_id uuid REFERENCES public.community_analysis_runs(id) ON DELETE SET NULL,
    cluster_id uuid REFERENCES public.complaint_clusters(id) ON DELETE SET NULL,
    jurisdiction_id uuid REFERENCES public.jurisdiction_boundaries(id) ON DELETE SET NULL,
    insight_type text NOT NULL
        CHECK (insight_type IN (
            'hotspot',
            'recurring_issue',
            'duplicate_pattern',
            'trend_increase',
            'environmental_risk_signal',
            'department_coordination'
        )),
    category text,
    locality_label text,
    title_en text NOT NULL,
    title_te text,
    explanation_en text NOT NULL,
    explanation_te text,
    supporting_evidence jsonb NOT NULL DEFAULT '[]'::jsonb,
    supporting_complaint_ids uuid[] NOT NULL DEFAULT '{}'::uuid[],
    report_count integer NOT NULL DEFAULT 0 CHECK (report_count >= 0),
    period_start timestamptz NOT NULL,
    period_end timestamptz NOT NULL,
    confidence numeric(4,3) NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    uncertainty_note text,
    is_health_signal boolean NOT NULL DEFAULT false,
    is_confirmed_diagnosis boolean NOT NULL DEFAULT false
        CHECK (is_confirmed_diagnosis = false),
    declares_outbreak boolean NOT NULL DEFAULT false
        CHECK (declares_outbreak = false),
    data_source text NOT NULL DEFAULT 'database'
        CHECK (data_source IN ('database', 'synthetic_demo')),
    is_simulated boolean NOT NULL DEFAULT false,
    review_status text NOT NULL DEFAULT 'pending_review'
        CHECK (review_status IN ('pending_review', 'acknowledged', 'dismissed', 'escalated')),
    reviewed_by uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    reviewed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT chk_insight_period_valid CHECK (period_end >= period_start)
);

CREATE INDEX IF NOT EXISTS idx_community_insights_sim_type
    ON public.community_insights (is_simulated, insight_type, review_status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_community_insights_cluster
    ON public.community_insights (cluster_id);

-- 7. Geographic Analytics Cache (privacy-safe pre-aggregated summaries only)
CREATE TABLE IF NOT EXISTS public.geographic_analytics_cache (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    cache_key text NOT NULL UNIQUE,
    metric_type text NOT NULL
        CHECK (metric_type IN ('overview', 'heatmap', 'trends', 'department_analytics')),
    period_start timestamptz NOT NULL,
    period_end timestamptz NOT NULL,
    privacy_min_reports integer NOT NULL DEFAULT 5 CHECK (privacy_min_reports >= 1),
    is_simulated boolean NOT NULL DEFAULT false,
    payload jsonb NOT NULL DEFAULT '{}'::jsonb,
    expires_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS idx_geo_analytics_cache_lookup
    ON public.geographic_analytics_cache (metric_type, is_simulated, expires_at);

-- 8. Attach updated_at triggers (reusing Phase 2 helper if present)
DO $$
DECLARE
    tbl text;
BEGIN
    FOREACH tbl IN ARRAY ARRAY[
        'community_analysis_runs',
        'complaint_clusters',
        'cluster_complaint_links',
        'community_insights',
        'geographic_analytics_cache'
    ]
    LOOP
        IF EXISTS (
            SELECT 1 FROM pg_proc p
            JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = 'public' AND p.proname = 'set_updated_at'
        ) THEN
            EXECUTE format(
                'DROP TRIGGER IF EXISTS trg_%I_updated_at ON public.%I; '
                'CREATE TRIGGER trg_%I_updated_at BEFORE UPDATE ON public.%I '
                'FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();',
                tbl, tbl, tbl, tbl
            );
        END IF;
    END LOOP;
END;
$$;

-- 9. PostGIS Spatial Query Functions (locked search_path = '')

-- 9a. Nearby complaint search using metric geography ST_DWithin / ST_Distance
CREATE OR REPLACE FUNCTION public.find_nearby_complaints_metric(
    p_lat double precision,
    p_lng double precision,
    p_radius_meters double precision DEFAULT 500.0,
    p_is_simulated boolean DEFAULT false,
    p_category text DEFAULT NULL,
    p_since timestamptz DEFAULT NULL,
    p_limit integer DEFAULT 50
)
RETURNS TABLE (
    complaint_id uuid,
    reference_code text,
    distance_meters double precision,
    categories text[],
    location_precision text,
    status text,
    created_at timestamptz
)
LANGUAGE sql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $$
    SELECT
        c.id AS complaint_id,
        c.reference_code,
        extensions.ST_Distance(
            c.location_point::extensions.geography,
            extensions.ST_SetSRID(extensions.ST_MakePoint(p_lng, p_lat), 4326)::extensions.geography
        ) AS distance_meters,
        c.structured_categories AS categories,
        c.location_precision,
        c.status,
        c.created_at
    FROM public.complaints c
    WHERE c.location_point IS NOT NULL
      AND c.is_simulated = p_is_simulated
      AND c.location_precision IN ('GPS_VERIFIED', 'ADDRESS_CONFIRMED', 'LOCALITY_APPROXIMATE')
      AND (p_category IS NULL OR p_category = ANY (c.structured_categories))
      AND (p_since IS NULL OR c.created_at >= p_since)
      AND extensions.ST_DWithin(
            c.location_point::extensions.geography,
            extensions.ST_SetSRID(extensions.ST_MakePoint(p_lng, p_lat), 4326)::extensions.geography,
            p_radius_meters
      )
    ORDER BY distance_meters ASC
    LIMIT GREATEST(1, LEAST(p_limit, 200));
$$;

-- 9b. Verified boundary lookup using ST_Contains / ST_Within (never guesses boundaries)
CREATE OR REPLACE FUNCTION public.resolve_verified_jurisdiction(
    p_lat double precision,
    p_lng double precision,
    p_location_precision text DEFAULT 'GPS_VERIFIED'
)
RETURNS TABLE (
    jurisdiction_id uuid,
    code text,
    name_en text,
    classification text,
    level text,
    is_synthetic boolean
)
LANGUAGE sql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $$
    SELECT
        jb.id AS jurisdiction_id,
        jb.code,
        jb.name_en,
        jb.classification,
        jb.level,
        jb.is_synthetic
    FROM public.jurisdiction_boundaries jb
    WHERE p_location_precision IN ('GPS_VERIFIED', 'ADDRESS_CONFIRMED')
      AND jb.is_active = true
      AND extensions.ST_Contains(
            jb.geom,
            extensions.ST_SetSRID(extensions.ST_MakePoint(p_lng, p_lat), 4326)
      )
      AND extensions.ST_Within(
            extensions.ST_SetSRID(extensions.ST_MakePoint(p_lng, p_lat), 4326),
            jb.geom
      )
    ORDER BY jb.level DESC
    LIMIT 5;
$$;

-- 9c. Privacy-preserving aggregated heatmap using projected metric grid snapping
--     Suppresses cells with fewer than p_min_reports distinct complaints.
CREATE OR REPLACE FUNCTION public.aggregate_complaint_heatmap(
    p_period_start timestamptz,
    p_period_end timestamptz,
    p_projected_srid integer DEFAULT 32644,
    p_cell_size_meters double precision DEFAULT 500.0,
    p_min_reports integer DEFAULT 5,
    p_category text DEFAULT NULL,
    p_is_simulated boolean DEFAULT false
)
RETURNS TABLE (
    cell_id text,
    cell_center_lat double precision,
    cell_center_lng double precision,
    report_count bigint,
    primary_category text
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = ''
AS $$
    WITH projected AS (
        SELECT
            c.id,
            coalesce(c.structured_categories[1], 'general_civic') AS cat,
            extensions.ST_SnapToGrid(
                extensions.ST_Transform(c.location_point, p_projected_srid),
                p_cell_size_meters
            ) AS snapped_pt
        FROM public.complaints c
        WHERE c.location_point IS NOT NULL
          AND c.is_simulated = p_is_simulated
          AND c.created_at >= p_period_start
          AND c.created_at <= p_period_end
          AND (p_category IS NULL OR p_category = ANY (c.structured_categories))
    )
    SELECT
        md5(extensions.ST_AsText(snapped_pt)) AS cell_id,
        extensions.ST_Y(extensions.ST_Transform(snapped_pt, 4326)) AS cell_center_lat,
        extensions.ST_X(extensions.ST_Transform(snapped_pt, 4326)) AS cell_center_lng,
        count(DISTINCT id) AS report_count,
        mode() WITHIN GROUP (ORDER BY cat) AS primary_category
    FROM projected
    GROUP BY snapped_pt
    HAVING count(DISTINCT id) >= GREATEST(5, p_min_reports)
    ORDER BY report_count DESC;
$$;

-- 10. Row Level Security & Least-Privilege Grants
ALTER TABLE public.community_analysis_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.complaint_clusters ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.cluster_complaint_links ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.community_insights ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.geographic_analytics_cache ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.community_analysis_runs FROM anon, authenticated;
REVOKE ALL ON TABLE public.complaint_clusters FROM anon, authenticated;
REVOKE ALL ON TABLE public.cluster_complaint_links FROM anon, authenticated;
REVOKE ALL ON TABLE public.community_insights FROM anon, authenticated;
REVOKE ALL ON TABLE public.geographic_analytics_cache FROM anon, authenticated;

GRANT SELECT ON TABLE public.community_analysis_runs TO authenticated;
GRANT SELECT, UPDATE ON TABLE public.complaint_clusters TO authenticated;
GRANT SELECT ON TABLE public.cluster_complaint_links TO authenticated;
GRANT SELECT, UPDATE ON TABLE public.community_insights TO authenticated;
GRANT SELECT ON TABLE public.geographic_analytics_cache TO authenticated;

-- Analysis runs: officers & admins only
CREATE POLICY community_analysis_runs_select_staff
    ON public.community_analysis_runs
    FOR SELECT
    TO authenticated
    USING (app_private.is_active_officer() OR app_private.is_admin());

-- Clusters: officers see non-suppressed or scoped clusters; admins see all
CREATE POLICY complaint_clusters_select_staff
    ON public.complaint_clusters
    FOR SELECT
    TO authenticated
    USING (
        app_private.is_admin()
        OR (
            app_private.is_active_officer()
            AND is_suppressed_for_privacy = false
        )
    );

CREATE POLICY complaint_clusters_update_staff
    ON public.complaint_clusters
    FOR UPDATE
    TO authenticated
    USING (app_private.is_admin() OR app_private.is_active_officer())
    WITH CHECK (app_private.is_admin() OR app_private.is_active_officer());

-- Cluster-complaint links: only authorized staff (exact complaint linkage stays private)
CREATE POLICY cluster_complaint_links_select_staff
    ON public.cluster_complaint_links
    FOR SELECT
    TO authenticated
    USING (app_private.is_admin() OR app_private.is_active_officer());

-- Community insights: officers & admins only
CREATE POLICY community_insights_select_staff
    ON public.community_insights
    FOR SELECT
    TO authenticated
    USING (app_private.is_admin() OR app_private.is_active_officer());

CREATE POLICY community_insights_update_staff
    ON public.community_insights
    FOR UPDATE
    TO authenticated
    USING (app_private.is_admin() OR app_private.is_active_officer())
    WITH CHECK (app_private.is_admin() OR app_private.is_active_officer());

-- Analytics cache: privacy-aggregated only; staff only
CREATE POLICY geographic_analytics_cache_select_staff
    ON public.geographic_analytics_cache
    FOR SELECT
    TO authenticated
    USING (app_private.is_admin() OR app_private.is_active_officer());

REVOKE ALL ON FUNCTION public.aggregate_complaint_heatmap(
    timestamptz, timestamptz, integer, double precision, integer, text, boolean
) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.aggregate_complaint_heatmap(
    timestamptz, timestamptz, integer, double precision, integer, text, boolean
) TO authenticated, service_role;
