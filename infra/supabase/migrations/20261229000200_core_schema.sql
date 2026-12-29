-- ============================================================================
-- PRAJAVOICE 360 — Phase 2 Migration 0002: Core Governance Database Schema
-- ============================================================================
-- Creates all 19 core application tables:
--   IDENTITY:              departments, profiles, officers
--   CIVIC SERVICES:        jurisdiction_boundaries, service_catalog
--   VOICE & EVIDENCE:      voice_sessions, evidence_files
--   COMPLAINT MANAGEMENT:  complaints, complaint_issues, complaint_assignments,
--                          complaint_history, duplicate_links
--   INTELLIGENCE:          agent_runs, risk_assessments, audit_logs
--   ACTION COORDINATION:   work_orders, approvals
--   KNOWLEDGE:             knowledge_documents, document_chunks
--
-- pgvector note:
--   The `vector` extension is enabled in migration 0001, but `document_chunks`
--   intentionally does NOT assume an arbitrary embedding dimension yet.
--   Add the `embedding extensions.vector(<dim>)` column and HNSW index only
--   after locking the embedding model (see docs/DATABASE_SCHEMA.md).
-- ============================================================================

-- ============================================================================
-- 1. IDENTITY
-- ============================================================================

CREATE TABLE public.departments (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    code integer NOT NULL UNIQUE CHECK (code > 0),
    slug text NOT NULL UNIQUE CHECK (slug ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'),
    name_en text NOT NULL,
    name_te text NOT NULL,
    description_en text,
    description_te text,
    is_provisional boolean NOT NULL DEFAULT false,
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE TABLE public.profiles (
    id uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    full_name text,
    phone text,
    preferred_language text NOT NULL DEFAULT 'en'
        CHECK (preferred_language IN ('en', 'te')),
    role text NOT NULL DEFAULT 'citizen'
        CHECK (role IN ('citizen', 'officer', 'admin')),
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX idx_profiles_role ON public.profiles (role);

-- ============================================================================
-- 2. CIVIC SERVICES & POSTGIS JURISDICTIONS
-- ============================================================================

CREATE TABLE public.jurisdiction_boundaries (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    code text NOT NULL UNIQUE,
    name_en text NOT NULL,
    name_te text,
    classification text NOT NULL
        CHECK (classification IN ('urban', 'rural', 'mixed')),
    level text NOT NULL
        CHECK (level IN (
            'state',
            'district',
            'municipality',
            'ward',
            'mandal',
            'gram_panchayat',
            'health_zone'
        )),
    parent_id uuid REFERENCES public.jurisdiction_boundaries(id) ON DELETE SET NULL,
    department_id uuid REFERENCES public.departments(id) ON DELETE SET NULL,
    geom extensions.geometry(MultiPolygon, 4326) NOT NULL,
    is_synthetic boolean NOT NULL DEFAULT true,
    source_note text NOT NULL DEFAULT 'Synthetic boundary for testing only — not an official government map.',
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT chk_jurisdiction_geom_valid CHECK (extensions.ST_IsValid(geom))
);

CREATE INDEX idx_jurisdiction_boundaries_geom
    ON public.jurisdiction_boundaries USING GIST (geom);
CREATE INDEX idx_jurisdiction_boundaries_classification
    ON public.jurisdiction_boundaries (classification, level) WHERE is_active;
CREATE INDEX idx_jurisdiction_boundaries_parent
    ON public.jurisdiction_boundaries (parent_id);

CREATE TABLE public.officers (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id uuid NOT NULL UNIQUE REFERENCES public.profiles(id) ON DELETE CASCADE,
    department_id uuid NOT NULL REFERENCES public.departments(id) ON DELETE RESTRICT,
    employee_code text NOT NULL UNIQUE,
    designation text NOT NULL,
    jurisdiction_id uuid REFERENCES public.jurisdiction_boundaries(id) ON DELETE SET NULL,
    jurisdiction_scope text NOT NULL DEFAULT 'assigned_jurisdiction'
        CHECK (jurisdiction_scope IN ('assigned_jurisdiction', 'department_wide')),
    can_approve_work_orders boolean NOT NULL DEFAULT false,
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT chk_officer_scope_requires_jurisdiction CHECK (
        jurisdiction_scope = 'department_wide' OR jurisdiction_id IS NOT NULL
    )
);

CREATE INDEX idx_officers_department_jurisdiction
    ON public.officers (department_id, jurisdiction_id) WHERE is_active;

CREATE TABLE public.service_catalog (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    code text NOT NULL UNIQUE,
    slug text NOT NULL UNIQUE CHECK (slug ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'),
    name_en text NOT NULL,
    name_te text NOT NULL,
    description_en text,
    description_te text,
    default_department_id uuid NOT NULL REFERENCES public.departments(id) ON DELETE RESTRICT,
    domain_type text NOT NULL
        CHECK (domain_type IN ('urban', 'rural', 'public_health', 'cross_cutting')),
    default_priority text NOT NULL DEFAULT 'medium'
        CHECK (default_priority IN ('low', 'medium', 'high', 'critical')),
    mapping_status text NOT NULL DEFAULT 'provisional'
        CHECK (mapping_status IN ('verified', 'provisional', 'demonstration')),
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX idx_service_catalog_department
    ON public.service_catalog (default_department_id) WHERE is_active;

-- ============================================================================
-- 3. VOICE SESSIONS (Privacy-by-default: no permanent raw audio storage)
-- ============================================================================

CREATE TABLE public.voice_sessions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    citizen_id uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    session_code text NOT NULL UNIQUE DEFAULT public.generate_reference_code('VS'),
    language text NOT NULL CHECK (language IN ('en', 'te', 'mixed')),
    stt_provider text,
    tts_provider text,
    duration_seconds integer CHECK (duration_seconds IS NULL OR duration_seconds >= 0),
    transcript_consent_given boolean NOT NULL DEFAULT false,
    transcript_text text,
    transcript_retention_expires_at timestamptz NOT NULL
        DEFAULT (timezone('utc', now()) + interval '90 days'),
    raw_audio_retained boolean NOT NULL DEFAULT false,
    audio_retention_expires_at timestamptz,
    session_status text NOT NULL DEFAULT 'active'
        CHECK (session_status IN ('active', 'completed', 'failed', 'purged')),
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT chk_voice_transcript_requires_consent CHECK (
        transcript_text IS NULL OR transcript_consent_given = true
    ),
    CONSTRAINT chk_voice_raw_audio_requires_expiry CHECK (
        raw_audio_retained = false OR audio_retention_expires_at IS NOT NULL
    )
);

CREATE INDEX idx_voice_sessions_citizen_created
    ON public.voice_sessions (citizen_id, created_at DESC);
CREATE INDEX idx_voice_sessions_retention
    ON public.voice_sessions (transcript_retention_expires_at)
    WHERE session_status <> 'purged';

-- ============================================================================
-- 4. COMPLAINT MANAGEMENT
-- ============================================================================

CREATE TABLE public.complaints (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    reference_code text NOT NULL UNIQUE DEFAULT public.generate_reference_code('PV'),
    citizen_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE RESTRICT,
    voice_session_id uuid REFERENCES public.voice_sessions(id) ON DELETE SET NULL,
    title_en text,
    title_te text,
    description_en text,
    description_te text,
    original_transcript text,
    original_language text NOT NULL DEFAULT 'en'
        CHECK (original_language IN ('en', 'te', 'mixed')),
    structured_categories text[] NOT NULL DEFAULT '{}'::text[],
    latitude double precision CHECK (latitude IS NULL OR (latitude >= -90 AND latitude <= 90)),
    longitude double precision CHECK (longitude IS NULL OR (longitude >= -180 AND longitude <= 180)),
    location_point extensions.geometry(Point, 4326),
    location_address text,
    area_classification text NOT NULL DEFAULT 'unknown'
        CHECK (area_classification IN ('urban', 'rural', 'unknown')),
    jurisdiction_id uuid REFERENCES public.jurisdiction_boundaries(id) ON DELETE SET NULL,
    primary_department_id uuid REFERENCES public.departments(id) ON DELETE RESTRICT,
    source_channel text NOT NULL DEFAULT 'web'
        CHECK (source_channel IN ('web', 'voice', 'officer_assisted', 'api')),
    priority text NOT NULL DEFAULT 'medium'
        CHECK (priority IN ('low', 'medium', 'high', 'critical')),
    status text NOT NULL DEFAULT 'submitted'
        CHECK (status IN (
            'submitted',
            'triaged',
            'assigned',
            'in_progress',
            'awaiting_approval',
            'resolved',
            'closed',
            'rejected',
            'duplicate'
        )),
    is_synthetic boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT chk_complaints_lat_lng_pair CHECK (
        (latitude IS NULL) = (longitude IS NULL)
    ),
    CONSTRAINT chk_complaints_has_content CHECK (
        nullif(btrim(coalesce(description_en, '')), '') IS NOT NULL
        OR nullif(btrim(coalesce(description_te, '')), '') IS NOT NULL
        OR nullif(btrim(coalesce(original_transcript, '')), '') IS NOT NULL
    )
);

CREATE INDEX idx_complaints_citizen_created
    ON public.complaints (citizen_id, created_at DESC);
CREATE INDEX idx_complaints_dept_jurisdiction_status
    ON public.complaints (primary_department_id, jurisdiction_id, status);
CREATE INDEX idx_complaints_status_priority
    ON public.complaints (status, priority, created_at DESC);
CREATE INDEX idx_complaints_location_point
    ON public.complaints USING GIST (location_point);
CREATE INDEX idx_complaints_categories_gin
    ON public.complaints USING GIN (structured_categories);

CREATE TABLE public.complaint_issues (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id uuid NOT NULL REFERENCES public.complaints(id) ON DELETE CASCADE,
    issue_number integer NOT NULL CHECK (issue_number > 0),
    service_id uuid REFERENCES public.service_catalog(id) ON DELETE SET NULL,
    department_id uuid REFERENCES public.departments(id) ON DELETE RESTRICT,
    category_label text NOT NULL,
    summary_en text,
    summary_te text,
    severity text NOT NULL DEFAULT 'medium'
        CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    status text NOT NULL DEFAULT 'open'
        CHECK (status IN (
            'open',
            'triaged',
            'assigned',
            'in_progress',
            'resolved',
            'closed',
            'rejected'
        )),
    is_ai_extracted boolean NOT NULL DEFAULT false,
    extraction_confidence numeric(4,3)
        CHECK (extraction_confidence IS NULL OR (extraction_confidence >= 0 AND extraction_confidence <= 1)),
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT uq_complaint_issue_number UNIQUE (complaint_id, issue_number),
    CONSTRAINT chk_issue_has_summary CHECK (
        nullif(btrim(coalesce(summary_en, '')), '') IS NOT NULL
        OR nullif(btrim(coalesce(summary_te, '')), '') IS NOT NULL
    )
);

CREATE INDEX idx_complaint_issues_complaint ON public.complaint_issues (complaint_id);
CREATE INDEX idx_complaint_issues_dept_status ON public.complaint_issues (department_id, status);
CREATE INDEX idx_complaint_issues_service ON public.complaint_issues (service_id);

CREATE TABLE public.complaint_assignments (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id uuid NOT NULL REFERENCES public.complaints(id) ON DELETE CASCADE,
    complaint_issue_id uuid REFERENCES public.complaint_issues(id) ON DELETE CASCADE,
    department_id uuid NOT NULL REFERENCES public.departments(id) ON DELETE RESTRICT,
    officer_id uuid REFERENCES public.officers(id) ON DELETE SET NULL,
    jurisdiction_id uuid REFERENCES public.jurisdiction_boundaries(id) ON DELETE SET NULL,
    assigned_by uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    assignment_status text NOT NULL DEFAULT 'active'
        CHECK (assignment_status IN ('active', 'transferred', 'completed', 'cancelled')),
    notes text,
    assigned_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    due_at timestamptz,
    completed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX idx_complaint_assignments_complaint
    ON public.complaint_assignments (complaint_id);
CREATE INDEX idx_complaint_assignments_officer_active
    ON public.complaint_assignments (officer_id, assignment_status)
    WHERE assignment_status = 'active';
CREATE INDEX idx_complaint_assignments_dept_jurisdiction
    ON public.complaint_assignments (department_id, jurisdiction_id, assignment_status);

CREATE TABLE public.complaint_history (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id uuid NOT NULL REFERENCES public.complaints(id) ON DELETE CASCADE,
    complaint_issue_id uuid REFERENCES public.complaint_issues(id) ON DELETE SET NULL,
    actor_profile_id uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    actor_type text NOT NULL
        CHECK (actor_type IN ('citizen', 'officer', 'admin', 'system', 'ai_agent')),
    event_type text NOT NULL,
    from_status text,
    to_status text,
    message_en text,
    message_te text,
    is_citizen_visible boolean NOT NULL DEFAULT true,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX idx_complaint_history_complaint_created
    ON public.complaint_history (complaint_id, created_at DESC);

CREATE TABLE public.duplicate_links (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    source_complaint_id uuid NOT NULL REFERENCES public.complaints(id) ON DELETE CASCADE,
    target_complaint_id uuid NOT NULL REFERENCES public.complaints(id) ON DELETE CASCADE,
    similarity_score numeric(5,4) NOT NULL
        CHECK (similarity_score >= 0 AND similarity_score <= 1),
    detection_method text NOT NULL
        CHECK (detection_method IN ('geospatial', 'text_similarity', 'vector', 'manual', 'hybrid')),
    review_status text NOT NULL DEFAULT 'candidate'
        CHECK (review_status IN ('candidate', 'confirmed', 'rejected')),
    reviewed_by uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    reviewed_at timestamptz,
    notes text,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT chk_duplicate_not_self CHECK (source_complaint_id <> target_complaint_id),
    CONSTRAINT uq_duplicate_pair UNIQUE (source_complaint_id, target_complaint_id)
);

CREATE INDEX idx_duplicate_links_target ON public.duplicate_links (target_complaint_id);

-- ============================================================================
-- 5. INTELLIGENCE (Agent Runs, Risk Assessments, Audit Logs)
-- ============================================================================

CREATE TABLE public.agent_runs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id uuid REFERENCES public.complaints(id) ON DELETE SET NULL,
    voice_session_id uuid REFERENCES public.voice_sessions(id) ON DELETE SET NULL,
    agent_name text NOT NULL,
    agent_version text NOT NULL DEFAULT '0.1.0',
    model_name text,
    status text NOT NULL DEFAULT 'queued'
        CHECK (status IN ('queued', 'running', 'succeeded', 'failed', 'requires_human_review')),
    approval_required boolean NOT NULL DEFAULT true,
    input_summary jsonb NOT NULL DEFAULT '{}'::jsonb,
    output_summary jsonb NOT NULL DEFAULT '{}'::jsonb,
    error_message text,
    latency_ms integer CHECK (latency_ms IS NULL OR latency_ms >= 0),
    token_usage jsonb NOT NULL DEFAULT '{}'::jsonb,
    started_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    completed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX idx_agent_runs_complaint_created
    ON public.agent_runs (complaint_id, created_at DESC);
CREATE INDEX idx_agent_runs_status ON public.agent_runs (status, created_at DESC);

CREATE TABLE public.risk_assessments (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id uuid REFERENCES public.complaints(id) ON DELETE CASCADE,
    jurisdiction_id uuid REFERENCES public.jurisdiction_boundaries(id) ON DELETE SET NULL,
    risk_category text NOT NULL
        CHECK (risk_category IN (
            'public_health',
            'sanitation',
            'water_safety',
            'infrastructure',
            'environmental',
            'emergency_safety'
        )),
    risk_level text NOT NULL
        CHECK (risk_level IN ('low', 'moderate', 'high', 'critical')),
    evidence jsonb NOT NULL DEFAULT '[]'::jsonb,
    explanation_en text NOT NULL,
    explanation_te text,
    confidence numeric(4,3) NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    is_medical_signal boolean NOT NULL DEFAULT false,
    -- Safety guard: AI-generated records must never represent medical diagnoses as confirmed facts
    is_confirmed_diagnosis boolean NOT NULL DEFAULT false
        CHECK (is_confirmed_diagnosis = false),
    assessed_by_type text NOT NULL DEFAULT 'ai_agent'
        CHECK (assessed_by_type IN ('ai_agent', 'officer', 'system')),
    agent_run_id uuid REFERENCES public.agent_runs(id) ON DELETE SET NULL,
    assessed_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    human_review_status text NOT NULL DEFAULT 'pending_review'
        CHECK (human_review_status IN (
            'pending_review',
            'reviewed',
            'confirmed_by_authority',
            'dismissed',
            'escalated'
        )),
    reviewed_by_officer_id uuid REFERENCES public.officers(id) ON DELETE SET NULL,
    reviewed_at timestamptz,
    review_notes text,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX idx_risk_assessments_complaint ON public.risk_assessments (complaint_id);
CREATE INDEX idx_risk_assessments_review_status
    ON public.risk_assessments (human_review_status, risk_level, assessed_at DESC);

CREATE TABLE public.audit_logs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_profile_id uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    actor_role text,
    actor_type text NOT NULL
        CHECK (actor_type IN ('citizen', 'officer', 'admin', 'ai_agent', 'service_role', 'system')),
    action text NOT NULL,
    table_name text NOT NULL,
    record_id uuid,
    complaint_id uuid REFERENCES public.complaints(id) ON DELETE SET NULL,
    request_id text,
    ip_address inet,
    old_values jsonb,
    new_values jsonb,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX idx_audit_logs_table_record ON public.audit_logs (table_name, record_id);
CREATE INDEX idx_audit_logs_actor_created ON public.audit_logs (actor_profile_id, created_at DESC);
CREATE INDEX idx_audit_logs_complaint ON public.audit_logs (complaint_id, created_at DESC);

-- ============================================================================
-- 6. ACTION COORDINATION (Strict Human-in-the-Loop Governance)
-- ============================================================================

CREATE TABLE public.work_orders (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    order_code text NOT NULL UNIQUE DEFAULT public.generate_reference_code('WO'),
    complaint_id uuid NOT NULL REFERENCES public.complaints(id) ON DELETE CASCADE,
    complaint_issue_id uuid REFERENCES public.complaint_issues(id) ON DELETE SET NULL,
    department_id uuid NOT NULL REFERENCES public.departments(id) ON DELETE RESTRICT,
    assigned_officer_id uuid REFERENCES public.officers(id) ON DELETE SET NULL,
    origin text NOT NULL DEFAULT 'ai_recommendation'
        CHECK (origin IN ('ai_recommendation', 'human_created')),
    status text NOT NULL DEFAULT 'ai_recommendation'
        CHECK (status IN (
            'ai_recommendation',
            'pending_approval',
            'approved',
            'rejected',
            'in_progress',
            'completed',
            'cancelled'
        )),
    title_en text NOT NULL,
    title_te text,
    action_summary_en text NOT NULL,
    action_summary_te text,
    estimated_priority text NOT NULL DEFAULT 'medium'
        CHECK (estimated_priority IN ('low', 'medium', 'high', 'critical')),
    created_by_profile_id uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    created_by_agent_run_id uuid REFERENCES public.agent_runs(id) ON DELETE SET NULL,
    approved_by uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    approved_at timestamptz,
    official_issued_at timestamptz,
    rejected_reason text,
    completed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT chk_work_order_approval_required CHECK (
        status NOT IN ('approved', 'in_progress', 'completed')
        OR (approved_by IS NOT NULL AND approved_at IS NOT NULL)
    ),
    CONSTRAINT chk_work_order_official_issue_requires_approval CHECK (
        official_issued_at IS NULL
        OR (
            status IN ('approved', 'in_progress', 'completed')
            AND approved_by IS NOT NULL
            AND approved_at IS NOT NULL
        )
    )
);

CREATE INDEX idx_work_orders_complaint ON public.work_orders (complaint_id);
CREATE INDEX idx_work_orders_dept_status ON public.work_orders (department_id, status);
CREATE INDEX idx_work_orders_officer ON public.work_orders (assigned_officer_id);

CREATE TABLE public.approvals (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    work_order_id uuid REFERENCES public.work_orders(id) ON DELETE CASCADE,
    complaint_id uuid REFERENCES public.complaints(id) ON DELETE CASCADE,
    risk_assessment_id uuid REFERENCES public.risk_assessments(id) ON DELETE CASCADE,
    approval_type text NOT NULL
        CHECK (approval_type IN (
            'work_order',
            'risk_escalation',
            'routing_override',
            'duplicate_confirmation',
            'public_health_notice'
        )),
    decision text NOT NULL DEFAULT 'pending'
        CHECK (decision IN ('pending', 'approved', 'rejected', 'changes_requested')),
    requested_by_type text NOT NULL
        CHECK (requested_by_type IN ('ai_agent', 'officer', 'system')),
    requested_by_profile_id uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    requested_by_agent_run_id uuid REFERENCES public.agent_runs(id) ON DELETE SET NULL,
    approver_profile_id uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
    approver_officer_id uuid REFERENCES public.officers(id) ON DELETE SET NULL,
    rationale text,
    decision_notes text,
    decided_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT chk_approval_target_present CHECK (
        num_nonnulls(work_order_id, complaint_id, risk_assessment_id) >= 1
    ),
    CONSTRAINT chk_approval_decision_metadata CHECK (
        decision = 'pending' OR (approver_profile_id IS NOT NULL AND decided_at IS NOT NULL)
    )
);

CREATE INDEX idx_approvals_decision_created ON public.approvals (decision, created_at DESC);
CREATE INDEX idx_approvals_work_order ON public.approvals (work_order_id);
CREATE INDEX idx_approvals_complaint ON public.approvals (complaint_id);

-- ============================================================================
-- 7. EVIDENCE FILES (Private Storage Bucket Metadata)
-- ============================================================================

CREATE TABLE public.evidence_files (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id uuid NOT NULL REFERENCES public.complaints(id) ON DELETE CASCADE,
    complaint_issue_id uuid REFERENCES public.complaint_issues(id) ON DELETE SET NULL,
    uploaded_by uuid NOT NULL REFERENCES public.profiles(id) ON DELETE RESTRICT,
    storage_bucket text NOT NULL DEFAULT 'complaint-evidence'
        CHECK (storage_bucket = 'complaint-evidence'),
    storage_path text NOT NULL UNIQUE,
    evidence_stage text NOT NULL DEFAULT 'before'
        CHECK (evidence_stage IN ('before', 'after', 'supporting', 'inspection')),
    mime_type text NOT NULL
        CHECK (mime_type IN ('image/jpeg', 'image/png', 'image/webp', 'application/pdf')),
    file_size_bytes bigint NOT NULL CHECK (file_size_bytes > 0 AND file_size_bytes <= 10485760),
    sha256_checksum text,
    original_filename text,
    is_verified_by_officer boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX idx_evidence_files_complaint_stage
    ON public.evidence_files (complaint_id, evidence_stage);
CREATE INDEX idx_evidence_files_uploaded_by ON public.evidence_files (uploaded_by);

-- ============================================================================
-- 8. KNOWLEDGE BASE (pgvector-ready; embedding dimension deferred by design)
-- ============================================================================

CREATE TABLE public.knowledge_documents (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    code text NOT NULL UNIQUE,
    department_id uuid REFERENCES public.departments(id) ON DELETE SET NULL,
    title_en text NOT NULL,
    title_te text,
    document_type text NOT NULL
        CHECK (document_type IN (
            'policy',
            'sop',
            'service_guideline',
            'health_advisory',
            'faq',
            'regulation'
        )),
    language text NOT NULL DEFAULT 'en'
        CHECK (language IN ('en', 'te', 'bilingual')),
    source_uri text,
    source_authority text,
    verification_status text NOT NULL DEFAULT 'synthetic_demo'
        CHECK (verification_status IN ('verified', 'provisional', 'synthetic_demo')),
    checksum_sha256 text,
    is_active boolean NOT NULL DEFAULT true,
    published_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX idx_knowledge_documents_department
    ON public.knowledge_documents (department_id) WHERE is_active;

CREATE TABLE public.document_chunks (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id uuid NOT NULL REFERENCES public.knowledge_documents(id) ON DELETE CASCADE,
    chunk_index integer NOT NULL CHECK (chunk_index >= 0),
    content text NOT NULL,
    language text NOT NULL DEFAULT 'en'
        CHECK (language IN ('en', 'te', 'bilingual')),
    token_count integer CHECK (token_count IS NULL OR token_count >= 0),
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    -- Embedding vector column is intentionally deferred until embedding model
    -- & dimension are confirmed. See docs/DATABASE_SCHEMA.md.
    embedding_model text,
    embedding_dimensions integer CHECK (embedding_dimensions IS NULL OR embedding_dimensions > 0),
    embedding_status text NOT NULL DEFAULT 'pending_model_selection'
        CHECK (embedding_status IN ('pending_model_selection', 'ready', 'outdated')),
    created_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    updated_at timestamptz NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT uq_document_chunk_index UNIQUE (document_id, chunk_index)
);

CREATE INDEX idx_document_chunks_document ON public.document_chunks (document_id);
CREATE INDEX idx_document_chunks_status ON public.document_chunks (embedding_status);

-- ============================================================================
-- 9. SPATIAL LOOKUP & INTEGRITY TRIGGERS
-- ============================================================================

-- PostGIS lookup: returns matching active jurisdictions covering (lat, lng).
-- Never uses LLM guesses to establish official boundaries.
CREATE OR REPLACE FUNCTION public.lookup_jurisdiction_by_point(
    p_lat double precision,
    p_lng double precision,
    p_classification text DEFAULT NULL
)
RETURNS TABLE (
    id uuid,
    code text,
    name_en text,
    name_te text,
    classification text,
    level text,
    department_id uuid,
    is_synthetic boolean
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public, extensions, pg_temp
AS $$
    SELECT
        jb.id,
        jb.code,
        jb.name_en,
        jb.name_te,
        jb.classification,
        jb.level,
        jb.department_id,
        jb.is_synthetic
    FROM public.jurisdiction_boundaries jb
    WHERE jb.is_active = true
      AND (p_classification IS NULL OR jb.classification = p_classification)
      AND extensions.ST_Covers(
          jb.geom,
          extensions.ST_SetSRID(extensions.ST_MakePoint(p_lng, p_lat), 4326)
      )
    ORDER BY
        CASE jb.level
            WHEN 'ward' THEN 1
            WHEN 'gram_panchayat' THEN 1
            WHEN 'health_zone' THEN 2
            WHEN 'municipality' THEN 3
            WHEN 'mandal' THEN 3
            WHEN 'district' THEN 4
            ELSE 5
        END,
        jb.code ASC;
$$;

-- Sync complaints.location_point from lat/lng and resolve jurisdiction via PostGIS
CREATE OR REPLACE FUNCTION public.sync_complaint_geography()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = public, extensions, pg_temp
AS $$
DECLARE
    v_match record;
BEGIN
    IF NEW.latitude IS NOT NULL AND NEW.longitude IS NOT NULL THEN
        NEW.location_point := extensions.ST_SetSRID(
            extensions.ST_MakePoint(NEW.longitude, NEW.latitude),
            4326
        );
        IF NEW.jurisdiction_id IS NULL THEN
            SELECT * INTO v_match
            FROM public.lookup_jurisdiction_by_point(NEW.latitude, NEW.longitude, NULL)
            LIMIT 1;
            IF FOUND THEN
                NEW.jurisdiction_id := v_match.id;
                IF NEW.area_classification = 'unknown'
                   AND v_match.classification IN ('urban', 'rural') THEN
                    NEW.area_classification := v_match.classification;
                END IF;
            END IF;
        END IF;
    ELSE
        NEW.location_point := NULL;
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_complaints_sync_geography
    BEFORE INSERT OR UPDATE OF latitude, longitude, jurisdiction_id
    ON public.complaints
    FOR EACH ROW
    EXECUTE FUNCTION public.sync_complaint_geography();

-- Prevent AI-originated work orders from being inserted as already approved/issued
CREATE OR REPLACE FUNCTION public.enforce_work_order_governance()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
    IF TG_OP = 'INSERT'
       AND NEW.origin = 'ai_recommendation'
       AND NEW.status NOT IN ('ai_recommendation', 'pending_approval') THEN
        RAISE EXCEPTION
            'AI-recommended work orders must start in ai_recommendation or pending_approval status.'
            USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_work_orders_governance
    BEFORE INSERT ON public.work_orders
    FOR EACH ROW
    EXECUTE FUNCTION public.enforce_work_order_governance();

-- Always create new auth users as 'citizen'; NEVER trust user_metadata roles.
CREATE OR REPLACE FUNCTION public.handle_new_auth_user()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
BEGIN
    INSERT INTO public.profiles (id, full_name, preferred_language, role)
    VALUES (
        NEW.id,
        NULLIF(btrim(coalesce(NEW.raw_user_meta_data ->> 'full_name', '')), ''),
        CASE
            WHEN NEW.raw_user_meta_data ->> 'preferred_language' IN ('en', 'te')
                THEN NEW.raw_user_meta_data ->> 'preferred_language'
            ELSE 'en'
        END,
        'citizen'
    )
    ON CONFLICT (id) DO NOTHING;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW
    EXECUTE FUNCTION public.handle_new_auth_user();

-- Block non-admin / non-service-role users from elevating their own role
CREATE OR REPLACE FUNCTION public.enforce_profile_role_immutability()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $$
DECLARE
    v_jwt_role text := coalesce(
        nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'role',
        ''
    );
BEGIN
    IF (NEW.role IS DISTINCT FROM OLD.role OR NEW.is_active IS DISTINCT FROM OLD.is_active)
       AND v_jwt_role <> 'service_role'
       AND current_user NOT IN ('postgres', 'supabase_admin', 'service_role') THEN
        RAISE EXCEPTION 'Only trusted administrators via server-side API may modify role or account status.'
            USING ERRCODE = '42501';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_profiles_role_immutability
    BEFORE UPDATE ON public.profiles
    FOR EACH ROW
    EXECUTE FUNCTION public.enforce_profile_role_immutability();

-- Append-only guard for audit_logs
CREATE TRIGGER trg_audit_logs_no_update
    BEFORE UPDATE OR DELETE ON public.audit_logs
    FOR EACH ROW
    EXECUTE FUNCTION public.prevent_audit_mutation();

-- updated_at triggers across all tables
DO $$
DECLARE
    v_table text;
BEGIN
    FOREACH v_table IN ARRAY ARRAY[
        'departments',
        'profiles',
        'jurisdiction_boundaries',
        'officers',
        'service_catalog',
        'voice_sessions',
        'complaints',
        'complaint_issues',
        'complaint_assignments',
        'complaint_history',
        'duplicate_links',
        'agent_runs',
        'risk_assessments',
        'audit_logs',
        'work_orders',
        'approvals',
        'evidence_files',
        'knowledge_documents',
        'document_chunks'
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
