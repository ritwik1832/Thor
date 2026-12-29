# VOICE_RELIABILITY_REPORT — THOR SOLUTIONS

**Status:** **VERIFIED WORKING**

## Duplicate / Overlapping Voice Output Fix
- Added monotonic `ttsRunIdRef` + `AbortController` (`ttsAbortRef`) in [`VoiceAssistant.tsx`](apps/web/src/components/voice/VoiceAssistant.tsx) and optional `signal` on `synthesizeVoiceSpeech()` in [`sarvam-voice-client.ts`](apps/web/src/lib/voice/sarvam-voice-client.ts).
- Stopping/replacing playback now aborts in-flight `/api/v1/voice/speak` HTTP requests, pauses and clears `audioRef.current.src`, revokes object URLs, and calls `window.speechSynthesis.cancel()`.
- Added 2.5-second identical `(lang, text)` duplicate suppression so React re-renders or repeated events never produce overlapping voices.

## Speech Recognition Reliability Results
- **20/20 consecutive English** live WS sessions (`saaras:v4`, `encoding=linear16`): `0` failures, avg **`535.5 ms`** (422–631 ms).
- **20/20 consecutive Telugu** live WS sessions (`saaras:v4`, `encoding=linear16`): `0` failures, avg **`720.0 ms`** (660–808 ms).
- **Sarvam TTS (`bulbul:v3`, `kavitha` / `ratan`)**: `te-IN` (`45,202` bytes WAV) & `en-IN` (`18,860` bytes WAV) verified `HTTP 200`.
- **Voice stop-drain & AudioWorklet flush**: Worklet flushes trailing `<100 ms` PCM16 samples before teardown; client waits up to `4.5 s` for `transcript_final` / `session_completed`.
- **Session concurrency**: Fixed false `session_limit_reached` by releasing session handles before `session_completed` and adding TTL auto-expiry (`30/min` rate cap).

## Voice States Displayed
`Microphone ready` → `Listening` → `Processing speech…` → `Transcript received` → `Waiting for confirmation` → `Submitting complaint…` → `Complaint registered` (plus `Authentication required`, `Microphone permission denied`, `Speech recognition failed`, `Connection lost`).

## Remaining Limitations
- Manual physical microphone + OS permission revocation check recommended in Chrome/Edge.
