# PRAJAVOICE 360 — Security Model (Phase 2)

## 1. Defense-in-Depth Layers

1. **Frontend Secret Isolation (`apps/web`)**: Only `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` may be configured in Next.js. `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_DB_URL`, `GEMINI_API_KEY`, and `SARVAM_API_KEY` are strictly backend-only.
2. **Backend Token Verification (`apps/api/app/core/security.py`)**: Bearer JWTs are verified through Supabase Auth (`GET /auth/v1/user`), avoiding hardcoded JWT signing algorithms (compatible with HS256/RS256/ES256 key rotation without requiring `SUPABASE_JWT_SECRET`).
3. **Database-First Role Trust**: Roles are read from `public.profiles.role` — **never** from `auth.users.raw_user_meta_data` or JWT `user_metadata`.
4. **User-Scoped PostgREST Calls**: Citizen and officer API routes forward the caller's own Bearer JWT so **PostgreSQL Row Level Security (RLS)** enforces every query inside the database.
5. **Explicit Grants + RLS**: `auto_expose_new_tables` is disabled in `infra/supabase/config.jsonc`, `PUBLIC`/`anon` privileges are revoked from all private tables, and RLS is enabled on all 19 public tables with **zero `USING (true)` policies**.
6. **Trigger-Level Invariants**: Even if a policy were misconfigured, database triggers block:
   - Self-elevation of `profiles.role` or `profiles.is_active`
   - Insertion of pre-approved AI `work_orders`
   - Mutation or deletion of `audit_logs`
   - Storage of AI medical signals as `is_confirmed_diagnosis = true`
   - Storage of voice transcripts without `transcript_consent_given = true`

## 2. Role Access Matrix

| Table / Resource | Anonymous (`anon`) | Citizen | Officer (Scoped) | Admin | Backend `service_role` |
|---|---|---|---|---|---|
| `departments`, `service_catalog` | Read active | Read active | Read active | Full | Full |
| `jurisdiction_boundaries` | None | Read active | Read active | Full | Full |
| `profiles` | None | Read/update own safe fields | Read/update own safe fields | Read all (role changes via backend `service_role`) | Full |
| `officers` | None | None | Read own record | Full | Full |
| `voice_sessions` | None | Own sessions only | None (unless own) | Read all | Full |
| `complaints` | None | Create (`submitted`) & read own | Read/update authorized dept + jurisdiction | Full | Full |
| `complaint_issues` | None | Create/read on own complaints | Read/create/update on authorized complaints | Full | Full |
| `complaint_assignments` | None | Read on own complaints | Read/create/update within authorized scope | Full | Full |
| `complaint_history` | None | Read `is_citizen_visible` + add citizen note | Read/add officer event on authorized complaints | Full | Full |
| `duplicate_links` | None | None | Read/review on authorized complaints | Full | Full |
| `agent_runs` | None | None | Read on authorized complaints | Read all | Full |
| `risk_assessments` | None | None | Read/review on authorized complaints | Full | Full |
| `audit_logs` | None | None | None | Read only | Insert/read (append-only) |
| `work_orders` | None | Read status on own complaints | Create draft; approve only with `can_approve_work_orders = true` & matching scope | Full | Full |
| `approvals` | None | None | Create pending; decide only with `can_approve_work_orders = true` & matching scope | Full | Full |
| `evidence_files` | None | Read/insert on own complaints | Read/insert on authorized complaints | Full | Full |
| `knowledge_documents`, `document_chunks` | None | None | Read active | Full | Full |
| Storage `complaint-evidence` | None | Select own; insert `before`/`supporting` | Select authorized; insert `after`/`inspection` | Select/insert/delete | Full |

## 3. Private Helper Functions (`app_private`)

All helper functions are defined inside the non-exposed `app_private` schema with `SECURITY DEFINER` and `SET search_path = ''`:

- `app_private.current_profile_role()`
- `app_private.is_admin()`
- `app_private.is_active_officer()`
- `app_private.officer_can_access_scope(p_department_id, p_jurisdiction_id)`
- `app_private.officer_can_approve_scope(p_department_id, p_jurisdiction_id)`
- `app_private.citizen_owns_complaint(p_complaint_id)`
- `app_private.officer_can_access_complaint(p_complaint_id)`
- `app_private.try_parse_uuid(p_text)`

All `public` `SECURITY DEFINER` functions (`lookup_jurisdiction_by_point`, `handle_new_auth_user`) also lock `SET search_path` explicitly.

## 4. Storage Security (`complaint-evidence`)

- **Private bucket**: `public = false`
- **File size limit**: `10 MiB` (`10,485,760` bytes), enforced in both FastAPI (`413`) and Supabase Storage.
- **Allowed MIME types**: `image/jpeg`, `image/png`, `image/webp`, `application/pdf`, enforced in both FastAPI (`415`) and Supabase Storage.
- **Path layout**: `<citizen_uuid>/<complaint_uuid>/<stage>/<unique_id>-<sanitized_stem>.<ext>` (filename traversal stripped in `evidence_service.py`).
- **Role-stage enforcement**: Citizens can only upload `before`/`supporting`; officers can upload `after`/`inspection` for authorized complaints only.
- **Raw voice recordings**: Not stored in this bucket by default.

## 5. Known Security Verification Gaps (Honest Status)

- Because Docker and live Supabase project credentials are not present on this workstation, the **Supabase Security Advisor** and **pgTAP live execution tests** (`infra/supabase/tests/database/`) have **not yet been executed against a running PostgreSQL instance**.
- Static SQL security assertions (`apps/api/tests/test_migrations_security.py`) and FastAPI auth/RLS-boundary mock tests (`apps/api/tests/test_api_supabase.py`) **have** passed.
- Run `npx supabase db lint` / Security Advisor in Supabase Studio immediately after linking your remote or local project.
