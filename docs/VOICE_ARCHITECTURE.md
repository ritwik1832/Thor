# PRAJAVOICE 360 — Real-Time Voice Architecture (Phase 4)

## 1. End-to-End Pipeline

```text
Citizen Microphone (typically 48 kHz or 44.1 kHz Float32 mono)
  │
  ▼
Browser AudioWorklet (`public/audio/pcm-processor.worklet.js`)
  • Anti-aliased boxcar resampling → 16,000 Hz mono
  • Signed 16-bit little-endian PCM encoding (`pcm_s16le`)
  • Buffered into 100 ms chunks (1,600 samples = 3,200 bytes)
  │
  ▼ WebSocket (`ws(s)://<api>/api/v1/voice/stream`, first-message JWT auth)
FastAPI Voice Proxy (`apps/api/app/api/v1/endpoints/voice.py`)
  • Origin validation + Supabase Auth verification
  • Per-user concurrency & rate limits (`VoiceSessionManager`)
  • PCM16 validation & base64 guardrails (≤128 KB)
  │
  ▼ WebSocket (`wss://api.sarvam.ai/speech-to-text-realtime/ws`)
Sarvam AI Saaras v4 (`saaras:v4`, `stream_type=fast`, `mode=codemix`)
  • Real interim `transcript.partial` & final `transcript.final`
  • VAD speech start/end events & detected language (`auto`, `te-IN`, `en-IN`)
  │
  ▼ Citizen Review & Confirmation (`VoiceAssistant.tsx`)
  • Allowlisted command router checks navigation commands first
  • Otherwise editable transcript + deterministic `/api/v1/voice/confirm`
  • Optional TTS read-back via `POST /api/v1/voice/speak` (`bulbul:v4-flash`)
  • Confirmed draft pre-fills `/citizen/report` (NEVER auto-submits!)
```

## 2. Backend Modules (`apps/api/app/voice/`)

- `config.py` — Official Sarvam endpoint URLs, audio constants (`16 kHz`, `100 ms`, `128 KB` chunk cap), operational safety limits, and speaker resolution (never guessing speaker IDs).
- `audio_utils.py` — Float32→Int16 conversion, boxcar/linear resampling, 100 ms chunking, strict PCM16 & base64 validation.
- `sarvam_stt.py` — Async WebSocket client for `wss://api.sarvam.ai/speech-to-text-realtime/ws` using `Api-Subscription-Key` header.
- `sarvam_tts.py` — Async REST client for `POST https://api.sarvam.ai/text-to-speech` using `bulbul:v4-flash` and persona format validation.
- `websocket_manager.py` — Concurrent stream limits (2/user) and sliding-window rate limits (10/min/user).
- `service.py` — Non-secret readiness status and deterministic Telugu/English confirmation prompts.
- `schemas.py` — Strict Pydantic models for all client/server WebSocket events, TTS, confirmation, and consent-gated session metadata.

## 3. WebSocket Event Protocol

**Client → Backend:**
- `authenticate` (`{ event, access_token }`) — required first message
- `start` (`{ event, language_code, mode?, stream_type?, sample_rate: 16000 }`)
- `audio` (`{ event, audio: "<base64 pcm16>" }`)
- `stop` (`{ event }`)
- `ping` (`{ event }`)

**Backend → Client:**
- `authenticated`, `ready`, `session_started`
- `vad_speech_start`, `vad_speech_end`
- `transcript_partial`, `transcript_final`, `language_detected`
- `pong`, `session_completed`, `voice_error`

## 4. Privacy & Database Migration

Migration `20261229000600_voice_session_confirmation.sql` adds `started_at`, `ended_at`, `transcript_confirmed`, and `confirmed_at` to `public.voice_sessions`, enforcing:
- **No permanent raw audio storage** (`raw_audio_retained = false`).
- **No unconfirmed transcript persistence** (requires BOTH `transcript_consent_given = true` AND `transcript_confirmed = true`).
- **90-day default retention expiry** (`transcript_retention_expires_at`).
