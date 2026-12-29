# PRAJAVOICE 360 — Voice Security & Privacy Design

## 1. Key Isolation
- `SARVAM_API_KEY` resides **exclusively** in `apps/api/.env` (backend-only, masked with Pydantic `SecretStr`).
- Browser **never** connects directly to `api.sarvam.ai` — all audio flows through the authenticated proxy:
  `Browser → FastAPI (/api/v1/voice/stream & /api/v1/voice/speak) → Sarvam AI`.

## 2. WebSocket Authentication & Hardening
- **No tokens in URL query strings**: Browsers send `{"event":"authenticate","access_token":"..."}` as the first WebSocket frame (10-second timeout).
- **Supabase Auth verification**: Token is validated via Supabase Auth (`GET /auth/v1/user`) + active `public.profiles` check **before** opening any upstream Sarvam socket.
- **Origin validation**: Rejects WebSocket upgrades from origins outside `CORS_ORIGINS` (close code `4403`).
- **Operational limits**:
  - Max 2 concurrent streams per user.
  - Max 10 new voice sessions per minute per user.
  - Max session duration: 180 seconds.
  - Idle timeout: 30 seconds.
  - Max audio chunk: 128,000 bytes (aligned 16-bit PCM).
- **Production transport**: Always deploy behind HTTPS/WSS (`wss://`).

## 3. Data Privacy Guarantees
- **Zero raw audio persistence**: Microphone PCM bytes are streamed ephemerally in memory and discarded immediately after forwarding.
- **Zero sensitive logs**: Access tokens, raw audio, and citizen transcripts are never written to application logs.
- **Consent + confirmation gate**: `POST /api/v1/voice/sessions` and migration `000600` enforce that transcripts cannot be saved unless **both** `transcript_consent_given = true` and `transcript_confirmed = true`.
- **No autonomous complaint submission**: Citizens must review, optionally edit, select categories, and explicitly click Submit on `/citizen/report`.
- **Safe voice commands**: Only allowlisted English/Telugu navigation actions execute; arbitrary URLs and scripts are rejected.
