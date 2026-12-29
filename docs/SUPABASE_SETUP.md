# PRAJAVOICE 360 — Supabase Local & Remote Setup Guide

## Current Status (Honest Report)

- Supabase CLI project files are initialized inside `infra/supabase/`.
- SQL migrations (`000100`–`000500`), synthetic dev seeds, and pgTAP tests are ready.
- **Migrations have NOT been applied to any local or remote database yet** because Docker, `psql`, and Supabase project credentials are not configured on this workstation.

---

## 1. Environment Variables

### Backend (`apps/api/.env`)
Copy `apps/api/.env.example` to `apps/api/.env` and fill in:

```env
SUPABASE_URL=https://<your-project-ref>.supabase.co
SUPABASE_PUBLISHABLE_KEY=<your-publishable-or-anon-key>
SUPABASE_SERVICE_ROLE_KEY=<your-service-role-key>
SUPABASE_DB_URL=postgresql://postgres:<password>@db.<your-project-ref>.supabase.co:5432/postgres
SUPABASE_EVIDENCE_BUCKET=complaint-evidence
```

> **Why is `SUPABASE_JWT_SECRET` omitted?**  
> FastAPI verifies user Bearer tokens via Supabase Auth (`GET /auth/v1/user`), which works with Supabase's current asymmetric/rotated signing keys without assuming HS256 or storing a legacy JWT secret.

> **Security**: Never commit `apps/api/.env` and never copy `SUPABASE_SERVICE_ROLE_KEY` or `SUPABASE_DB_URL` into `apps/web`.

### Frontend (`apps/web/.env.local`)
Copy `apps/web/.env.example` to `apps/web/.env.local` and fill in:

```env
NEXT_PUBLIC_APP_NAME="PRAJAVOICE 360"
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_SUPABASE_URL=https://<your-project-ref>.supabase.co
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=<your-publishable-or-anon-key>
```

---

## 2. Option A — Run Locally with Docker + Supabase CLI

1. Install Docker Desktop and start it.
2. From the repository root:
   ```powershell
   npx.cmd supabase start --workdir infra
   npx.cmd supabase db reset --workdir infra
   ```
   This applies all 5 migrations and loads `infra/supabase/seeds/001_synthetic_test_data.sql`.
3. Run the pgTAP database test suite:
   ```powershell
   npx.cmd supabase test db --workdir infra
   ```
4. Check local status & copy keys into `apps/api/.env` and `apps/web/.env.local`:
   ```powershell
   npx.cmd supabase status --workdir infra
   ```

---

## 3. Option B — Link & Push to a Hosted Supabase Project

1. Create a project in the Supabase Dashboard (PostgreSQL 17 recommended).
2. Authenticate and link the repository's `infra/supabase` workspace:
   ```powershell
   npx.cmd supabase login
   npx.cmd supabase link --project-ref <your-project-ref> --workdir infra
   ```
3. Preview and push migrations (includes departments 10/12/25 and provisional services — does **not** load synthetic boundary polygons):
   ```powershell
   npx.cmd supabase db push --dry-run --workdir infra
   npx.cmd supabase db push --workdir infra
   ```
4. Open **Supabase Dashboard → Advisors → Security Advisor** and verify zero high-severity warnings (confirm RLS enabled on all 19 tables, locked `search_path`, and private `complaint-evidence` bucket).
5. (Optional, dev/staging only) Load synthetic boundary polygons for PostGIS testing via SQL Editor or `psql` using `infra/supabase/seeds/001_synthetic_test_data.sql`. **Never** treat those synthetic boxes as official government boundaries.

---

## 4. Verify FastAPI Connectivity

After populating `apps/api/.env`, restart uvicorn and check:

- `GET http://localhost:8000/api/v1/health` → expect `"supabase": "configured"` and `"database_status": "reachable"`.
- `GET http://localhost:8000/api/v1/departments` → expect Departments `10`, `12`, and `25`.
- `GET http://localhost:8000/api/v1/departments/services` → expect 9 services marked `"mapping_status": "provisional"`.
