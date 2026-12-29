# PRAJAVOICE 360 — Database Architecture (Phase 2)

## 1. Overview

PRAJAVOICE 360 uses **Supabase PostgreSQL 17**, **PostGIS**, **pgvector**, **Supabase Auth**, and **Supabase Storage**, managed via **Supabase CLI migrations** inside `infra/supabase/`.

```text
Next.js (apps/web)
  │  Public keys ONLY (NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY)
  ▼
FastAPI Backend (apps/api)
  │  Verifies Bearer JWT via Supabase Auth (/auth/v1/user)
  │  Forwards user JWT to PostgREST so PostgreSQL RLS enforces isolation
  │  Reserves SUPABASE_SERVICE_ROLE_KEY strictly for trusted server-side tasks
  ▼
Supabase PostgreSQL + PostGIS + pgvector + Storage
  ├── extensions schema : pgcrypto, postgis, vector
  ├── app_private schema: SECURITY DEFINER RLS helpers (not exposed via API)
  ├── public schema     : 19 governance tables with RLS enabled on EVERY table
  └── storage schema    : private `complaint-evidence` bucket (public = false)
```

## 2. Migration Layout

| Migration File | Purpose |
|---|---|
| `infra/supabase/migrations/20261229000100_extensions_and_helpers.sql` | Creates `extensions` & `app_private` schemas, enables `pgcrypto`, `postgis`, `vector`, and adds locked-`search_path` helpers (`set_updated_at`, `prevent_audit_mutation`, `generate_reference_code`). |
| `infra/supabase/migrations/20261229000200_core_schema.sql` | Creates all 19 core tables, constraints, GiST/GIN/B-tree indexes, PostGIS lookup function `lookup_jurisdiction_by_point`, geography sync trigger, work-order governance trigger, auth profile trigger, and role immutability trigger. |
| `infra/supabase/migrations/20261229000300_rls_and_grants.sql` | Creates `app_private` authorization helpers, enables RLS on all 19 tables, applies explicit least-privilege `GRANT`s, and creates all RLS policies (zero `USING (true)` policies). |
| `infra/supabase/migrations/20261229000400_storage_policies.sql` | Configures private `complaint-evidence` bucket (10 MiB max, JPEG/PNG/WebP/PDF) and path-scoped storage RLS policies. |
| `infra/supabase/migrations/20261229000500_reference_departments_and_services.sql` | Seeds reference departments (10, 12, 25) and 9 initial service categories clearly marked `provisional`. |
| `infra/supabase/seeds/001_synthetic_test_data.sql` | Development-only **synthetic** PostGIS bounding boxes and demo knowledge chunk (never real government boundaries). |

## 3. Core Architectural Decisions

1. **Multi-issue complaints**: One citizen report (`complaints`) can spawn multiple independent `complaint_issues` routed to different departments (e.g., drainage → Dept 10 and stagnant water → Dept 25).
2. **Deterministic geospatial routing**: `jurisdiction_boundaries.geom` (`MultiPolygon`, SRID 4326) and `complaints.location_point` (`Point`, SRID 4326) use **PostGIS GiST indexes** and `ST_Covers`. Official boundaries are never guessed by LLMs.
3. **Human-in-the-loop governance**: Database `CHECK` constraints and triggers enforce that AI-recommended `work_orders` cannot start as `approved` or carry `official_issued_at` without `approved_by` and `approved_at`.
4. **Medical safety**: `risk_assessments.is_confirmed_diagnosis` is constrained to `false` so AI-generated health signals are never stored as confirmed medical diagnoses.
5. **Voice privacy by default**: `voice_sessions` does not permanently store raw audio by default (`raw_audio_retained = false`), requires `transcript_consent_given = true` to store transcripts, and enforces a retention expiry (`90 days` default).
6. **Deferred pgvector dimension**: The `vector` extension is enabled, and `document_chunks` tracks `embedding_model`, `embedding_dimensions`, and `embedding_status`. No arbitrary `vector(<dim>)` column is added until the embedding model is formally selected (see proposed options in [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md)).
7. **Auto-exposure disabled locally**: `infra/supabase/config.jsonc` sets `"auto_expose_new_tables": false` so explicit `GRANT`s are mandatory alongside RLS.

## 4. Proposed Embedding Model Options (Deferred)

| Candidate Model | Supported Dimensions | Notes |
|---|---|---|
| `gemini-embedding-001` (recommended to evaluate) | `768`, `1536`, or `3072` (MRL) | Multilingual quality including Telugu + English; aligns with existing Google Gemini stack. |
| `text-embedding-004` | `768` | Legacy/check availability before selecting. |

Once confirmed in Phase 3, add a migration creating:
```sql
ALTER TABLE public.document_chunks
    ADD COLUMN embedding extensions.vector(<CONFIRMED_DIM>);

CREATE INDEX idx_document_chunks_embedding_hnsw
    ON public.document_chunks USING hnsw (embedding extensions.vector_cosine_ops);
```
