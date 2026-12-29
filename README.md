# PRAJAVOICE 360

> **One Voice. Connected Governance.**  
> Voice-First Autonomous Urban–Rural Governance & Community Health Intelligence Platform  
> Built by **Team Thor** · Category: **Agentic AI — Voice Agent**

**ప్రజావాయిస్ 360** connects Telugu- and English-speaking urban and rural citizens with municipal, Panchayat, and public-health authorities through one accessible voice interaction backed by a 9-agent LangGraph architecture, privacy-preserving geospatial intelligence, and human-in-the-loop governance.

> **Honest Integration Status:** Development Phases 1–14 are complete and verified by automated tests (`70/70` backend pytest, `21/21` frontend Vitest, `13` built Next.js routes). Official government portal APIs are **not connected** — **GOVCONNECT 360 runs in labeled `DEMO` mock mode (`GOVCONNECT_MODE=mock`)**. Paid fine-tuning is **locked (`ENABLE_FINE_TUNING=false`)**.

---

## Key Features
- **Voice-First Rural UX:** Natural Telugu, English, and code-mixed speech intake (`saaras:v4` STT / `bulbul:v4-flash` TTS), verbal follow-ups, and explicit YES/NO consent — zero mandatory typing or citizen PDF uploads.
- **9 Specialized Agents:** Voice, Issue Understanding, PostGIS Jurisdiction, Community Intelligence, Public Health Risk (non-diagnostic), Action Planning, Resolution Monitoring, GOVCONNECT 360, and Optional Vision Intelligence.
- **Privacy-Preserving Geo-AI:** Projected metric UTM DBSCAN (`EPSG:32644`), Leaflet interactive heatmap suppressing cells with `< 5` distinct reports, and 5-factor duplicate detection (never auto-merges).
- **EXIF/GPS-Safe Optional Vision:** Validates JPEG/PNG/WebP magic bytes + Pillow decode, rejects PDFs/spoofed files, and strips all EXIF/GPS metadata server-side.
- **Audited Lifecycle & Escalation:** Finite-state machine enforcing officer confirmation + evidence before closure; 8 SLA/stall/reopen signals with human-gated escalation.
- **THOR Model Lab & Demo Control:** Reproducible baseline evaluation, PII-redacted datasets, zero-leakage splits, locked Vertex AI SFT JSONL validation, and admin-only demo reset (`/admin/demo-control`).

---

## Architecture
See [submission/diagrams/SYSTEM_ARCHITECTURE.md](submission/diagrams/SYSTEM_ARCHITECTURE.md) and the full [Hackathon Submission Package](submission/README.md).

```text
apps/web/                     Next.js 16 + React 19 + TypeScript + Tailwind + Leaflet (Vercel config)
apps/api/                     FastAPI + LangGraph + google-genai + Sarvam + Pillow (Cloud Run Dockerfile)
infra/supabase/migrations/    12 SQL migrations (PostgreSQL + PostGIS + pgvector* + RLS + Storage)
docs/                         Technical, security, evaluation, and demo documentation
submission/                   Complete competition submission package & pitch deck outline
presentation/                 Pitch source outline
```

---

## Quick Start

### 1. Environment Variables
Copy templates (never commit real `.env` files):
```powershell
Copy-Item apps/api/.env.example apps/api/.env
Copy-Item apps/web/.env.example apps/web/.env.local
```
- **Backend only (`apps/api/.env`):** `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `VISION_MODEL`, `SARVAM_API_KEY`, `SARVAM_STT_MODEL`, `SARVAM_TTS_MODEL`, `SARVAM_TTS_TELUGU_SPEAKER`, `SARVAM_TTS_ENGLISH_SPEAKER`, `GOVCONNECT_MODE=mock`, `ENABLE_FINE_TUNING=false`, `ALLOW_PAID_TUNING_JOBS=false`.
- **Frontend public only (`apps/web/.env.local`):** `NEXT_PUBLIC_APP_NAME`, `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`.

### 2. Run Backend (`apps/api`)
```powershell
cd apps/api
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### 3. Run Frontend (`apps/web`)
```powershell
cd apps/web
npm.cmd install
npm.cmd run dev
```

### 4. Automated Verification
```powershell
# Backend
cd apps/api; .\.venv\Scripts\ruff.exe check .; .\.venv\Scripts\pytest.exe -v

# Frontend
cd apps/web; npm.cmd run lint; npx.cmd tsc --noEmit; npm.cmd test; npm.cmd run build
```

---

## Security & Current Limitations
- **Strict secret isolation:** No private keys in `apps/web` or Git history; RLS enabled on every table with zero `USING (true)` policies.
- **No fabricated claims:** Public-health alerts never diagnose diseases or declare outbreaks; `GOVCONNECT` mock references always carry `DEMO-` prefixes.
- **Open live prerequisites:** Remote Supabase migrations (`000100`–`001200`) pending push, `GEMINI_API_KEY` verification/rotation needed, `SARVAM_TTS_*_SPEAKER` IDs unset, live Telugu human audio WER and rural usability sessions pending.

See [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) and [docs/PRODUCTION_READINESS_AUDIT.md](docs/PRODUCTION_READINESS_AUDIT.md).
