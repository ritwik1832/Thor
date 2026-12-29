# PRAJAVOICE 360 — System Architecture

## 1. Overview

PRAJAVOICE 360 is a multilingual (Telugu and English), voice-first, multi-agent governance and community health intelligence platform. It is structured as a clean monorepo separating the citizen/officer web client from the backend orchestration API.

## 2. Target Architecture (Multi-Phase)

```text
Citizen (Mobile / Web / Voice — Telugu & English)
        │
        ▼
┌─────────────────────────────────────────┐
│  apps/web (Next.js + TypeScript + UI)   │
│  • Accessible citizen voice interface   │
│  • Officer approval command console     │
│  • Public-only NEXT_PUBLIC_* config     │
└──────────────────┬──────────────────────┘
                   │ HTTPS / JSON / Audio (via API)
                   ▼
┌─────────────────────────────────────────┐
│  apps/api (FastAPI + Pydantic)          │
│  • Health & readiness API (Phase 1)     │
│  • Sarvam AI STT/TTS adapter (Phase 2+) │
│  • LangGraph multi-agent core (Phase 2+)│
│  • Human-approval gate engine (Phase 3) │
└───────┬───────────────────────┬─────────┘
        │                       │
        ▼                       ▼
  Google Gemini API    Supabase (Postgres,
  & Sarvam AI API      PostGIS, pgvector,
  (backend-only keys)  Auth, Storage)
```

## 3. Planned Multi-Agent Boundaries (Phase 2+)

Each future agent will live in its own independently testable module under `apps/api/app/agents/`:

1. **Intake & Language Agent** — Processes validated transcripts (Telugu/English) into structured citizen issue schemas.
2. **Domain Triage Agent** — Classifies requests across **Urban Infrastructure**, **Rural Services**, and **Public Health**.
3. **Geospatial & Deduplication Agent** — Uses PostGIS + pgvector (planned) to identify nearby or recurring reports.
4. **Community Health Intelligence Agent** — Flags potential cluster patterns for human public-health review.
5. **Routing & Approval Gate Agent** — Prepares recommended department routing and draft actions **requiring explicit human officer approval**.

## 4. Human-in-the-Loop Governance

No autonomous agent may directly execute an official government action, modify citizen records, or claim an official dispatch without explicit human officer approval recorded with an audit trail.

## 5. Security Boundaries

- **Frontend (`apps/web`)**: Never stores or receives private API keys (`GEMINI_API_KEY`, `SARVAM_API_KEY`, `SUPABASE_SERVICE_ROLE_KEY`).
- **Backend (`apps/api`)**: Loads secrets exclusively through environment variables validated by Pydantic `BaseSettings`.
- **Database (`infra/supabase`)**: Migrations and Row-Level Security (RLS) policies will be version-controlled under `infra/supabase/migrations/`.
