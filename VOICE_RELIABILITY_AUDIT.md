# THOR SOLUTIONS — Voice Command Reliability Audit

**Date:** 2026-12-30  
**Scope:** End-to-end debugging of intermittent microphone capture, Sarvam Saaras v4 WebSocket streaming, `/api/v1/voice/stream`, voice command routing, and frontend feedback states.  
**Git Branch:** `main` (`https://github.com/ritwik1832/Thor.git`)

---

## 1. Root Causes Discovered

1. **Client-side `stop()` destroyed the WebSocket before `transcript_final` arrived (PRIMARY CAUSE)**
   - In [`apps/web/src/lib/voice/sarvam-voice-client.ts`](apps/web/src/lib/voice/sarvam-voice-client.ts), `LiveVoiceSession.stop()` called `this.cleanup()` on the line immediately after `ws.send({"event": "stop"})` — setting `sock.onmessage = null` and calling `sock.close()` immediately.
   - Reproduced directly in our benchmark (`IMMEDIATE_CLOSE_WITHOUT_DRAIN`: **`partials=0, finals=[], ok=False`**).
2. **AudioWorklet dropped up to 99 ms of trailing speech**
   - [`apps/web/public/audio/pcm-processor.worklet.js`](apps/web/public/audio/pcm-processor.worklet.js) only emitted full 100 ms (`1,600`-sample) chunks. Short utterances or immediate stops discarded samples still in `outBuffer`.
3. **Stale/prematurely held WebSocket concurrency slots (REPRODUCED LIVE)**
   - Before fixing, the benchmark showed **`EN #02` through `TE #20` (39/39 sessions) rejected with `session_limit_reached`** because `voice_session_manager.release()` ran *after* `await stt_stream.close()` and *after* sending `session_completed`.
   - `VoiceSessionManager` also used a bare `int` counter with no stale-session expiry and a tight `10/min` rate cap.
4. **Missing `"Show departments"` / `"శాఖలను చూపించు"` voice command definitions**
   - Not present in [`voice-command-registry.ts`](apps/web/src/lib/voice/voice-command-registry.ts), causing those utterances to fail routing.
5. **Generic `"Command error"` UI badge masking actual causes**
   - [`VoiceAssistant.tsx`](apps/web/src/components/voice/VoiceAssistant.tsx) and [`VoiceStatus.tsx`](apps/web/src/components/voice/VoiceStatus.tsx) mapped auth failures, connection drops, provider errors, and silence all to `voiceState="error"` (`"Command error"`).
   - Pressing stop also jumped directly to `"completed"` instead of `"processing"` while waiting for `transcript_final`, and lacked per-utterance deduplication against duplicate final events.

*(Note: Sarvam Saaras v4 Realtime WS endpoint `wss://api.sarvam.ai/speech-to-text-realtime/ws`, auth header `Api-Subscription-Key`, and `encoding=linear16` were verified healthy across all 40 consecutive live runs.)*

---

## 2. Files Modified

- [`apps/web/public/audio/pcm-processor.worklet.js`](apps/web/public/audio/pcm-processor.worklet.js)
- [`apps/web/src/lib/voice/sarvam-voice-client.ts`](apps/web/src/lib/voice/sarvam-voice-client.ts)
- [`apps/web/src/lib/voice/voice-types.ts`](apps/web/src/lib/voice/voice-types.ts)
- [`apps/web/src/lib/voice/voice-command-registry.ts`](apps/web/src/lib/voice/voice-command-registry.ts)
- [`apps/web/src/components/voice/VoiceStatus.tsx`](apps/web/src/components/voice/VoiceStatus.tsx)
- [`apps/web/src/components/voice/VoiceAssistant.tsx`](apps/web/src/components/voice/VoiceAssistant.tsx)
- [`apps/web/src/lib/i18n/en.ts`](apps/web/src/lib/i18n/en.ts) & [`apps/web/src/lib/i18n/te.ts`](apps/web/src/lib/i18n/te.ts)
- [`apps/api/app/voice/config.py`](apps/api/app/voice/config.py)
- [`apps/api/app/voice/websocket_manager.py`](apps/api/app/voice/websocket_manager.py)
- [`apps/api/app/api/v1/endpoints/voice.py`](apps/api/app/api/v1/endpoints/voice.py)
- [`apps/web/src/test/voice-router.test.ts`](apps/web/src/test/voice-router.test.ts), [`apps/web/src/test/citizen-voice.test.tsx`](apps/web/src/test/citizen-voice.test.tsx), [`apps/api/tests/test_voice.py`](apps/api/tests/test_voice.py)

---

## 3. Fixes Implemented

1. **Graceful stop & drain pipeline** (`pcm-processor.worklet.js`, `sarvam-voice-client.ts`):
   - Worklet now handles `"flush"` messages to emit trailing PCM16 samples (`outWriteIndex > 0`).
   - `LiveVoiceSession.stop()` flushes the worklet, waits `60 ms`, stops the mic cleanly, sends `{"event": "stop"}`, and keeps the WebSocket open (up to `4.5 s`) until `session_completed` arrives.
   - Added `draining` guard to prevent duplicate concurrent sessions and false disconnect alerts during graceful drain.
2. **Leak-proof session concurrency & TTL expiry** (`websocket_manager.py`, `config.py`, `voice.py`):
   - Replaced bare `int` counters with opaque per-session handle maps (`dict[str, float]`) with idempotent `release(user_id, session_handle)` and automatic stale-slot expiry (`max_session_seconds + 15 s`).
   - Released the slot **before** sending `session_completed` and awaiting `stt_stream.close()`.
   - Raised `max_sessions_per_minute` from `10` to `30` to allow rapid back-to-back commands.
3. **Complete bilingual command routing** (`voice-command-registry.ts`):
   - Added `show_departments` (`"Show departments"`, `"శాఖలను చూపించు"`, `"open directory"`, etc.) routing to `/directory`.
   - Verified `"Open my complaints"`, `"Check complaint status"`, `"Report a drainage problem"` (stays `complaint_description`, never hijacked), `"నా ఫిర్యాదులు చూపించు"`, and `"నా ఫిర్యాదు స్థితి చెప్పు"`.
4. **Honest, granular UI states & deduplication** (`VoiceStatus.tsx`, `VoiceAssistant.tsx`, `en.ts`, `te.ts`):
   - Added distinct states: `Microphone ready`, `Listening`, `Processing speech…`, `Transcript received — review below`, `Executing command…`, `Command completed`, `Microphone permission denied`, `Authentication required`, `Speech recognition failed`, `Connection lost`, `Voice quota unavailable`.
   - Added duplicate `transcript_final` guard, silence feedback (`"No speech detected"`), and partial-transcript preservation (never auto-executing incomplete partials).

---

## 4. Live Reliability Test Results (Post-Fix)

Ran consecutive live sessions through FastAPI `/api/v1/voice/stream` → live **Sarvam Saaras v4 Realtime WS** (`encoding=linear16`, `16 kHz` mono PCM16, `stream_type=fast`, `mode=codemix`):

| Benchmark | Total | Succeeded | Failed | Missing Transcripts | Conn Failures | Avg Latency | Min / Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Before fix (repro burst)** | 40 | 1 | 39 | 39 | 39 | — | `session_limit_reached` |
| **20 consecutive English** (10 short + 10 long alternating) | **20** | **20** | **0** | **0** | **0** | **535.5 ms** | 422.4 / 630.7 ms |
| **20 consecutive Telugu** | **20** | **20** | **0** | **0** | **0** | **720.0 ms** | 659.8 / 807.8 ms |

Sample exact finals:
- EN short: `"Open my complaints."`
- EN long: `"Open my complaints. Drainage is blocked near the school."`
- TE: `"మా గ్రామంలో drainage block అయింది. నా ఫిర్యాదులు చూపించు."`

Edge cases tested:
- **Silence (1 s zero PCM)**: `conn_failed=False`, `errors=[]`, `partials=0`, `finals=[]` (UI displays `"No speech detected"`, executes no command).
- **Immediate client close without drain** (old bug reproduction): `finals=[]`, confirms draining is essential (now implemented in `LiveVoiceSession.stop()`).
- **Invalid auth token**: Rejected cleanly with `{"event": "voice_error", "code": "unauthorized", ...}`.

*(Note: Live benchmark mocked Supabase `/auth/v1/user` + `/rest/v1/profiles` solely to keep 40 rapid runs independent of remote Auth rate limits; real Supabase JWT auth + `/api/v1/voice/stream` was already verified live in `THOR_SOLUTIONS_SYSTEM_AUDIT.md`.)*

---

## 5. Remaining Limitations

- **Physical browser microphone & permission-denial testing** (hardware noise floor, echo cancellation, OS mic revocation) still requires manual verification in a real browser tab (Chrome/Edge).
- **Background noise / overlapping speech**: STT accuracy depends on microphone quality and Sarvam's VAD; incomplete partials are intentionally shown for manual review rather than auto-executed.
- **No automatic infinite reconnect**: After a dropped network connection, the UI honestly shows `"Connection lost"` so the citizen taps once to reconnect cleanly (preventing runaway reconnect loops or surprise audio capture).

---

## 6. Exact Commands to Restart & Test Both Servers

```powershell
# Terminal 1 — FastAPI Backend (from repo root)
Set-Location apps\api
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 — Next.js Frontend (from repo root)
Set-Location apps\web
npm.cmd run dev
```

Then open `http://localhost:3000/citizen/home`, sign in, and test:
- English: `"Open my complaints"`, `"Show departments"`, `"Check complaint status"`, `"Report a drainage problem"`
- Telugu: `"నా ఫిర్యాదులు చూపించు"`, `"శాఖలను చూపించు"`, `"నా ఫిర్యాదు స్థితి చెప్పు"`
- Diagnostics console (admin): `http://localhost:3000/admin/voice-diagnostics`
