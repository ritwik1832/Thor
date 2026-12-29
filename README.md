# PRAJAVOICE 360

> **Voice-First Autonomous Urban–Rural Governance & Community Health Intelligence Platform**  
> Built by **Team Thor** · Category: **Agentic AI — Voice Agent**

**ప్రజావాయిస్ 360** — Connecting citizens with urban, rural, and public-health authorities through accessible, multilingual (Telugu & English) voice intelligence and human-approved governance workflows.

> **Phase 1 Status:** Foundation established. Live AI orchestration (Google Gemini + LangGraph), voice processing (Sarvam AI STT/TTS), database schemas (Supabase PostgreSQL / PostGIS / pgvector), and officer approval consoles are planned for subsequent phases. **No mock AI functionality or simulated government integrations are represented as live.**

---

## Monorepo Structure

```text
.
├── apps/
│   ├── web/                    # Next.js (App Router), React, TypeScript, Tailwind CSS, shadcn/ui
│   └── api/                    # Python, FastAPI, Pydantic backend service
├── infra/
│   └── supabase/
│       ├── migrations/         # Future SQL migrations (PostgreSQL, PostGIS, pgvector)
│       └── seeds/              # Future development seed scripts
├── docs/                       # Architecture & phase documentation
├── scripts/                    # Local setup & verification PowerShell helpers
├── .github/
│   └── workflows/ci.yml        # Automated CI for backend & frontend
├── .env.example                # Reference environment variables (no secrets)
├── .gitignore                  # Git ignore rules
├── AGENTS.md                   # Engineering & safety guidelines
└── README.md
```

---

## Planned Technology Stack

| Layer | Technology | Phase 1 Status |
|---|---|---|
| Frontend | Next.js, React, TypeScript, Tailwind CSS, shadcn/ui | Implemented |
| Backend | Python 3.13, FastAPI, Pydantic, Uvicorn | Implemented |
| AI Orchestration | Google Gemini API, LangGraph | Planned (Phase 2+) |
| Voice | Sarvam AI STT & TTS (Telugu & English) | Planned (Phase 2+) |
| Database & Auth | Supabase PostgreSQL, PostGIS, pgvector, Auth, Storage | Planned (Phase 2+) |
| Testing & CI | pytest, Vitest, Testing Library, Ruff, ESLint, GitHub Actions | Implemented |

---

## Quick Start

### Prerequisites
- **Node.js** 20+ (tested on v24.19.0) and **npm**
- **Python** 3.11+ (tested on 3.13.1 via `py -3.13`)
- **Git**

### 1. Environment Setup

Copy the example environment files (never commit real `.env` files):

```powershell
Copy-Item apps/api/.env.example apps/api/.env
Copy-Item apps/web/.env.example apps/web/.env.local
```

### 2. Backend (`apps/api`)

```powershell
cd apps/api
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

> On macOS/Linux, use `python3 -m venv .venv` and `./.venv/bin/uvicorn app.main:app --reload --port 8000`.

Verify health endpoint:
- http://localhost:8000/health
- http://localhost:8000/api/v1/health
- Interactive OpenAPI docs: http://localhost:8000/docs

### 3. Frontend (`apps/web`)

```powershell
cd apps/web
npm install
npm run dev
```

> Note for Windows PowerShell users: if script execution policy blocks `npm`, use `npm.cmd` and `npx.cmd`.

Open http://localhost:3000 in your browser.

---

## Automated Checks

Run checks individually or via [`scripts/run-checks.ps1`](scripts/run-checks.ps1):

```powershell
# Backend
cd apps/api
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\pytest.exe

# Frontend
cd apps/web
npm.cmd run lint
npx.cmd tsc --noEmit
npm.cmd test
npm.cmd run build
```

---

## Governance & Safety Principles

- **Human-in-the-loop**: Every official government action must require explicit human officer approval.
- **Honest status reporting**: Service readiness endpoints report unconfigured integrations accurately as `not_configured`.
- **Secret isolation**: Private keys (`GEMINI_API_KEY`, `SARVAM_API_KEY`, `SUPABASE_SERVICE_ROLE_KEY`) belong only in `apps/api/.env` and are never exposed to `apps/web`.
- **Original branding**: Inspired by mythic storm-and-horizon command aesthetics without copyrighted logos or character artwork.

---

## Documentation

- [Architecture Overview](docs/architecture.md)
- [Phase 1 Foundation Scope](docs/phase-1-foundation.md)
- [Engineering & Agent Guidelines](AGENTS.md)
