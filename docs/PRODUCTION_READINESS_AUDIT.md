# Production Readiness & Security Audit (Phase 11)

## Deployment Architecture
- **Frontend:** Vercel (`apps/web/`, Next.js 16.5.3, [vercel.json](file:///c:/Users/Dell/OneDrive/Desktop/Thor/apps/web/vercel.json))
- **Backend:** Google Cloud Run (`apps/api/`, FastAPI + Uvicorn non-root container, [Dockerfile](file:///c:/Users/Dell/OneDrive/Desktop/Thor/apps/api/Dockerfile))
- **Database / Auth / Storage:** Supabase PostgreSQL + PostGIS + pgvector + RLS (`infra/supabase/migrations/000100`–`001200`)
- **Secrets Management:** Google Cloud Secret Manager (inject runtime secrets into Cloud Run; NEVER store in `NEXT_PUBLIC_*` or Git)

## Environment Strategy
| Environment | Frontend | Backend | GOVCONNECT Mode | Fine-Tuning |
| --- | --- | --- | --- | --- |
| Local Development | `.env.local` | `apps/api/.env` | `mock` | `ENABLE_FINE_TUNING=false` |
| Staging / Hackathon Demo | Vercel Preview Env | Cloud Run Staging + Secret Manager | `mock` | `ENABLE_FINE_TUNING=false` |
| Production | Vercel Production Env | Cloud Run Prod + Secret Manager | `assisted` or approved `official_api` | `ALLOW_PAID_TUNING_JOBS=false` |

## Automated Security Audit Results
- **Tracked `.env` check:** ONLY `.env.example`, `apps/api/.env.example`, `apps/web/.env.example` are tracked. Zero real `.env` or `.env.local` files tracked.
- **Hardcoded secret scan:** ZERO API keys, JWTs, `sb_secret_`, or `AIza...` literals found in `apps/web/src` or `apps/api/app`.
- **SQL migration static audit (`test_migrations_security.py`):** All 12 migrations pass — zero `USING (true)` / `WITH CHECK (true)` policies, locked `SET search_path = ''` on every `SECURITY DEFINER` function, deferred `pgvector` dimension, private Storage bucket `complaint-evidence`.
- **Hardening applied in Phase 11:**
  - Explicit CORS `allow_headers` allowlist (replaced `["*"]`).
  - Added `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Permissions-Policy` headers on both FastAPI and Next.js.
  - Non-root `USER app` Cloud Run `Dockerfile` with `.dockerignore` excluding `.env` and tests.

## Open Production Blockers (Must Be Resolved Before Public Launch)
| Severity | Component | Finding | Action Required |
| --- | --- | --- | --- |
| **Critical** | Supabase Remote DB | Migrations `000100`–`001200` have not been pushed remotely (`/rest/v1/departments` returns HTTP 404). | Run `npx supabase db push` against target project with PostGIS enabled. |
| **Critical** | Live Persistence | `voice_assistant`, `community`, `monitoring`, `govconnect` mock, and `model_lab` use in-memory state. | Wire repositories to live Supabase tables after migrations are applied. |
| **High** | Gemini API Key | Live `google-genai` probe previously returned `ClientError`. | Rotate/verify `GEMINI_API_KEY` in Google AI Studio & store in Secret Manager. |
| **High** | Sarvam TTS Speakers | `SARVAM_TTS_TELUGU_SPEAKER` & `SARVAM_TTS_ENGLISH_SPEAKER` are empty. | Configure valid `bulbul:v4-flash` `<name>_<lang>_<style>` IDs. |
| **High** | Government Portals | No official Puramithra / MeeKosam / CPGRAMS / Health API credentials. | Keep `GOVCONNECT_MODE=mock` for hackathon demo; never present as live filing. |
| **Medium** | Live Speech & Eval | Real human Telugu/English audio WER tests not yet executed. | Record consented samples and benchmark via THOR Model Lab. |
| **Medium** | Frontend Env Naming | Code reads `NEXT_PUBLIC_API_URL` (standard). | Set `NEXT_PUBLIC_API_URL` in Vercel (matches existing `apps/web/src/lib/env.ts`). |
| **Medium** | `npm` Audit | Transitive dev/tooling advisories reported during `npm install`. | Review `npm audit` and upgrade non-breaking dependencies before prod launch. |

## Prompt Truncation Note
The Phase 11 specification ended inside `PART 4: SECURITY AUD`. Completed security hardening, Cloud Run + Vercel deployment configs, environment template updates, honest readiness audit, and verification checks following `AGENTS.md`.
