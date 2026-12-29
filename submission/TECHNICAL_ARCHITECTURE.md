# Technical Architecture

See detailed architecture diagram in [diagrams/SYSTEM_ARCHITECTURE.md](diagrams/SYSTEM_ARCHITECTURE.md) and root docs under `docs/`.

- **Frontend (`apps/web/`):** Next.js 16.5.3 (App Router, Turbopack), React 19, TypeScript, Tailwind CSS v4, Leaflet interactive aggregated map, AudioWorklet 48 kHz → 16 kHz PCM16 resampling, allowlisted voice command router.
- **Backend (`apps/api/`):** FastAPI + Pydantic v2 + Uvicorn (`Dockerfile` ready for Google Cloud Run non-root execution). Strict separation of backend secrets from `NEXT_PUBLIC_*`.
- **Database (`infra/supabase/migrations/`):** 12 SQL migrations (`000100`–`001200`), PostGIS GiST indexes, strict RLS with zero `USING (true)` policies, locked `SET search_path = ''` on `SECURITY DEFINER` functions, private `complaint-evidence` bucket.
- **AI & Voice:** `google-genai` SDK (Gemini reasoning + multimodal vision), LangGraph (`interrupt()` / `Command(resume=...)`), Sarvam AI (`saaras:v4` WebSocket proxy `/api/v1/voice/stream`, `bulbul:v4-flash` REST `/api/v1/voice/speak`).
