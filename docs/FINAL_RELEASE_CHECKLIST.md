# Final Release Checklist

- [x] Zero tracked `.env` / `.env.local` files
- [x] Zero hardcoded API keys, JWTs, or service-role secrets in source
- [x] All 12 SQL migrations pass static RLS / `search_path` / deferred-pgvector security checks
- [x] CORS header allowlist + security headers configured on FastAPI & Next.js
- [x] Cloud Run `Dockerfile` (non-root) & Vercel `vercel.json` committed
- [x] `GOVCONNECT_MODE=mock` clearly labeled across backend & UI
- [x] Paid fine-tuning locked (`ENABLE_FINE_TUNING=false`, `ALLOW_PAID_TUNING_JOBS=false`)
- [x] Admin-only RBAC verified on `/api/v1/model-lab/*` and `/api/v1/demo-control/*`
- [x] Full backend (`ruff` + `pytest`) & frontend (`eslint` + `tsc` + `vitest` + `next build`) green
- [ ] Apply migrations `000100`–`001200` to remote Supabase project
- [ ] Verify/rotate `GEMINI_API_KEY` & configure `SARVAM_TTS_*_SPEAKER` IDs
- [ ] Deploy Cloud Run + Vercel preview URLs and run live smoke test
