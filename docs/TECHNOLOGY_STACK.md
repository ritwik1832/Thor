# Technology Stack

- **Frontend:** Next.js 16.5.3 (App Router, Turbopack), React 19, TypeScript, Tailwind CSS v4, Leaflet, Vitest, ESLint.
- **Backend:** Python 3.13, FastAPI, Pydantic v2, Uvicorn, Pillow, `httpx`, `websockets`, Ruff, pytest.
- **AI & Orchestration:** Google Gemini (`google-genai` SDK), LangGraph (`interrupt()` / `Command(resume=...)`).
- **Voice:** Sarvam AI (`saaras:v4` WebSocket STT, `bulbul:v4-flash` REST TTS), Browser Web Audio / AudioWorklet 48 kHz → 16 kHz PCM16.
- **Database & Security:** Supabase PostgreSQL, PostGIS (GiST), pgvector (dim deferred), Supabase Auth, private Storage bucket `complaint-evidence`, RLS on every table.
- **Deployment Target:** Vercel (frontend), Google Cloud Run (non-root Docker backend), Google Cloud Secret Manager, GitHub Actions CI.
