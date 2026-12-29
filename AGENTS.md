# AGENTS.md — PRAJAVOICE 360 Engineering Guidelines

This file documents the architectural principles, coding rules, and safety boundaries for contributors and AI coding agents working on **PRAJAVOICE 360** (Team Thor).

## 1. Mission & Current Phase
- **Goal**: Build a multilingual (Telugu & English), voice-first, multi-agent AI platform connecting citizens with urban, rural, and public-health authorities.
- **Current Status**: **Phase 1 — Foundation Only**.
  - Do **not** implement fake AI responses, fake speech-to-text/text-to-speech, or mock government portal submissions.
  - All future AI agents and external integrations must clearly declare whether they are configured and live.

## 2. Repository Layout
- `apps/web/` — Next.js (App Router) + React + TypeScript + Tailwind CSS + shadcn/ui-style components.
- `apps/api/` — Python + FastAPI + Pydantic backend API.
- `infra/supabase/migrations/` — Future PostgreSQL + PostGIS + pgvector schema migrations.
- `infra/supabase/seeds/` — Future development seed data.
- `docs/` — Architecture and phase documentation.
- `scripts/` — Cross-app developer setup and verification scripts.
- `.github/workflows/` — Continuous integration pipelines.

## 3. Non-Negotiable Security & Governance Rules
1. **Separation of concerns**: Keep frontend (`apps/web`) and backend (`apps/api`) cleanly separated.
2. **Environment variables**: Never hardcode API keys or secrets. Never commit `.env` or `.env.local` files.
3. **Frontend secret isolation**: Only `NEXT_PUBLIC_*` non-sensitive values may be read in `apps/web`. Never expose Gemini, Sarvam, or Supabase service-role keys in frontend code.
4. **Human-in-the-loop governance**: Any future action that dispatches notices, routes official grievances, or updates government records **must** require explicit human officer approval.
5. **Honest integrations**: Never represent simulated, stubbed, or local-only workflows as live government integrations.
6. **No destructive Git operations**: Never force-push or destroy existing repository history.

## 4. Visual Identity & Accessibility Rules
- Original **Thor / Asgard-inspired** aesthetic: deep navy backgrounds, electric blue highlights, warm gold accents, subtle lightning/energy motifs.
- **No copyrighted Marvel logos, names, or character artwork.**
- Accessibility is a first-class requirement for rural and urban citizens:
  - Maintain strong color contrast (WCAG AA+).
  - Support keyboard navigation and visible focus rings.
  - Respect `prefers-reduced-motion`.
  - Keep layouts responsive and language-ready for English and Telugu (`Noto Sans Telugu`).

## 5. Future AI Agent Design Contract (Phase 2+)
- Place each LangGraph agent in its own module under `apps/api/app/agents/`.
- Keep agents **independently testable** with typed Pydantic input/output schemas and dependency-injected external clients (Gemini, Sarvam, Supabase).
- Include structured logging, error handling, and explicit approval-gate metadata on any action recommendation.

## 6. Verification Commands
- Backend (`apps/api`):
  - `ruff check .`
  - `pytest`
- Frontend (`apps/web`):
  - `npm run lint`
  - `npx tsc --noEmit`
  - `npm test`
  - `npm run build`
