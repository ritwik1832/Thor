# PRAJAVOICE 360 — Complete Database Schema Reference (Phase 2)

All 19 application tables reside in `public`, use **UUID primary keys** (`gen_random_uuid()`), include `created_at` and `updated_at` (`timestamptz`, UTC), and enforce **Row Level Security (RLS)**.

## Entity Relationship Summary

```text
auth.users ──1:1── profiles ──1:1── officers ──N:1── departments
                       │               │                   │
                       │               └──N:1── jurisdiction_boundaries (PostGIS MultiPolygon, GiST)
                       │
                       ├──1:N── voice_sessions
                       └──1:N── complaints (Point, GiST) ──1:N── complaint_issues ──N:1── service_catalog
                                    ├──1:N── complaint_assignments
                                    ├──1:N── complaint_history
                                    ├──N:M── duplicate_links
                                    ├──1:N── evidence_files (private bucket: complaint-evidence)
                                    ├──1:N── agent_runs
                                    ├──1:N── risk_assessments (is_confirmed_diagnosis = false)
                                    ├──1:N── work_orders (human approval checks)
                                    ├──1:N── approvals
                                    └──1:N── audit_logs (append-only)

knowledge_documents ──1:N── document_chunks (pgvector-prepared; dimension deferred)
```

## Table Inventory

### Identity
1. **`public.departments`** — Civic department master records (`code` UNIQUE: `10`, `12`, `25`), bilingual names (`name_en`, `name_te`), `is_provisional`, `is_active`.
2. **`public.profiles`** — 1:1 with `auth.users(id)` (`ON DELETE CASCADE`). Stores `full_name`, `phone`, `preferred_language` (`en`/`te`), `role` (`citizen`/`officer`/`admin`), `is_active`. Role is never copied from `raw_user_meta_data`.
3. **`public.officers`** — 1:1 with `profiles(id)`. Stores `department_id`, `employee_code` (UNIQUE), `designation`, `jurisdiction_id`, `jurisdiction_scope` (`assigned_jurisdiction` | `department_wide`), `can_approve_work_orders`, `is_active`. CHECK prevents missing `jurisdiction_id` unless scope is explicitly `department_wide`.

### Civic Services
4. **`public.jurisdiction_boundaries`** — `code` (UNIQUE), `name_en`/`name_te`, `classification` (`urban`/`rural`/`mixed`), `level` (`state`/`district`/`municipality`/`ward`/`mandal`/`gram_panchayat`/`health_zone`), `parent_id`, `department_id`, `geom extensions.geometry(MultiPolygon, 4326)` with **GiST index** & `ST_IsValid` CHECK, `is_synthetic` (default `true`), `source_note`.
5. **`public.service_catalog`** — `code`/`slug` (UNIQUE), bilingual names/descriptions, `default_department_id`, `domain_type`, `default_priority`, `mapping_status` (`verified`/`provisional`/`demonstration`). Initial 9 services are marked `provisional`.

### Voice & Evidence
6. **`public.voice_sessions`** — `citizen_id`, `session_code` (UNIQUE), `language`, `stt_provider`, `tts_provider`, `duration_seconds`, `transcript_consent_given`, `transcript_text` (CHECK requires consent), `transcript_retention_expires_at` (default 90 days), `raw_audio_retained` (default `false`; CHECK requires expiry if true), `session_status`.
7. **`public.evidence_files`** — `complaint_id`, `complaint_issue_id`, `uploaded_by`, `storage_bucket` (CHECK = `'complaint-evidence'`), `storage_path` (UNIQUE), `evidence_stage` (`before`/`after`/`supporting`/`inspection`), `mime_type` (JPEG/PNG/WebP/PDF), `file_size_bytes` (`<= 10 MiB`), `sha256_checksum`, `original_filename`, `is_verified_by_officer`.

### Complaint Management
8. **`public.complaints`** — `reference_code` (UNIQUE `PV-YYYY-XXXXXXXX`), `citizen_id`, `voice_session_id`, bilingual `title_en`/`title_te` & `description_en`/`description_te`, `original_transcript`, `original_language`, `structured_categories` (GIN index), `latitude`/`longitude` (paired CHECK + bounds CHECK), `location_point extensions.geometry(Point, 4326)` (GiST index, synced by trigger), `location_address`, `area_classification` (`urban`/`rural`/`unknown`), `jurisdiction_id`, `primary_department_id`, `source_channel`, `priority`, `status`.
9. **`public.complaint_issues`** — Independent issues per complaint (`UNIQUE (complaint_id, issue_number)`), `service_id`, `department_id`, `category_label`, bilingual `summary_en`/`summary_te`, `severity`, `status`, `is_ai_extracted`, `extraction_confidence` (`0..1`).
10. **`public.complaint_assignments`** — Tracks department/officer/jurisdiction routing (`active`/`transferred`/`completed`/`cancelled`), `assigned_by`, `due_at`, `completed_at`.
11. **`public.complaint_history`** — Progress/event timeline (`actor_type`, `event_type`, `from_status`, `to_status`, bilingual messages, `is_citizen_visible`, `metadata`).
12. **`public.duplicate_links`** — Candidate/confirmed/rejected duplicate links between distinct complaints (`source_complaint_id <> target_complaint_id`), `similarity_score` (`0..1`), `detection_method`, `review_status`, `reviewed_by`.

### Intelligence
13. **`public.agent_runs`** — Audit trace for future LangGraph runs (`agent_name`, `agent_version`, `model_name`, `status`, `approval_required` default `true`, `input_summary`, `output_summary`, `error_message`, `latency_ms`, `token_usage`).
14. **`public.risk_assessments`** — `complaint_id`, `jurisdiction_id`, `risk_category`, `risk_level`, `evidence` (JSONB), bilingual explanations, `confidence` (`0..1`), `is_medical_signal`, `is_confirmed_diagnosis` (**CHECK = `false`**), `assessed_by_type`, `agent_run_id`, `assessed_at`, `human_review_status`, `reviewed_by_officer_id`, `reviewed_at`, `review_notes`.
15. **`public.audit_logs`** — Append-only security trail (`actor_profile_id`, `actor_role`, `actor_type`, `action`, `table_name`, `record_id`, `complaint_id`, `request_id`, `ip_address`, `old_values`, `new_values`). Trigger blocks `UPDATE` and `DELETE`.

### Action Coordination
16. **`public.work_orders`** — `order_code` (UNIQUE `WO-YYYY-XXXXXXXX`), `complaint_id`, `complaint_issue_id`, `department_id`, `assigned_officer_id`, `origin` (`ai_recommendation`/`human_created`), `status` (`ai_recommendation`/`pending_approval`/`approved`/`rejected`/`in_progress`/`completed`/`cancelled`), `approved_by`, `approved_at`, `official_issued_at`, `rejected_reason`, `completed_at`. CHECK constraints and trigger prevent AI-recommended orders from starting as approved or being marked officially issued without human approval.
17. **`public.approvals`** — `work_order_id`/`complaint_id`/`risk_assessment_id` (at least one required), `approval_type`, `decision` (`pending`/`approved`/`rejected`/`changes_requested`), `requested_by_type`, `approver_profile_id`, `approver_officer_id`, `rationale`, `decision_notes`, `decided_at` (required for non-pending decisions).

### Knowledge (pgvector-Prepared)
18. **`public.knowledge_documents`** — `code` (UNIQUE), `department_id`, bilingual titles, `document_type`, `language`, `source_uri`, `source_authority`, `verification_status` (`verified`/`provisional`/`synthetic_demo`), `checksum_sha256`, `is_active`, `published_at`.
19. **`public.document_chunks`** — `document_id`, `chunk_index` (`UNIQUE (document_id, chunk_index)`), `content`, `language`, `token_count`, `metadata`, `embedding_model`, `embedding_dimensions`, `embedding_status` (`pending_model_selection`/`ready`/`outdated`). **Vector column intentionally deferred** until embedding model & dimension are confirmed.

## Initial Reference Data (Migration `000500`)

- **Department 10**: Municipal Administration & Urban Development (`maud`)
- **Department 12**: Panchayat Raj & Rural Development (`prrd`)
- **Department 25**: Health, Medical & Family Welfare (`hmfw`)
- **9 Provisional Services**: Garbage collection, Drainage, Sewage, Road damage, Streetlights, Drinking water, Stagnant water, Sanitation, Public health inspection (all flagged `mapping_status = 'provisional'`).

## Database Functions

- `public.lookup_jurisdiction_by_point(p_lat, p_lng, p_classification)` — PostGIS `ST_Covers` lookup ordered from finest level (`ward`/`gram_panchayat`) to coarsest (`district`).
- `public.sync_complaint_geography()` — Trigger keeping `location_point` synced and auto-filling `jurisdiction_id` via PostGIS when NULL.
- `public.handle_new_auth_user()` — Trigger creating `profiles` row always with `role = 'citizen'`.
- `public.enforce_profile_role_immutability()` — Trigger blocking role/status elevation outside `service_role` / DB admin.
- `public.enforce_work_order_governance()` — Trigger requiring AI-originated work orders to start unapproved.
- `public.prevent_audit_mutation()` — Trigger keeping `audit_logs` append-only.
