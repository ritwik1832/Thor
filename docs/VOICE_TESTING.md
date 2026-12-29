# PRAJAVOICE 360 — Voice Testing Guide

## 1. Automated Unit & Mocked Tests (CI-Safe)

Backend (`apps/api`):
```powershell
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\pytest.exe -v
```
Covers PCM16 conversion, 48 kHz → 16 kHz resampling, 100 ms chunking, URL/event normalization, TTS speaker validation, quota/error handling, consent-gated session storage, WebSocket first-message auth rejection, partial/final transcript forwarding, and concurrency limits.

Frontend (`apps/web`):
```powershell
npm.cmd run lint
npx.cmd tsc --noEmit
npm.cmd test
npm.cmd run build
```
Covers browser resampling math (`audio-resample.test.ts`), allowlisted command router (`voice-router.test.ts`), `VoiceAssistant` unavailable/command UX (`citizen-voice.test.tsx`), i18n parity, and `RoleGuard`.

> **Honesty Rule**: Mocked unit tests verify code paths and security boundaries — they do **not** prove live Sarvam transcription accuracy or TTS audio quality.

## 2. Live Manual & Provider Verification

Before claiming full real-world voice verification:
1. Ensure `SARVAM_API_KEY` is valid in `apps/api/.env`.
2. Configure valid `bulbul:v4-flash` speaker persona IDs in `SARVAM_TTS_TELUGU_SPEAKER` and `SARVAM_TTS_ENGLISH_SPEAKER`.
3. Push Phase 2 & 4 Supabase migrations so login/session auth succeeds.
4. Start backend (`uvicorn app.main:app --port 8000`) and frontend (`npm.cmd run dev`).
5. Sign in on `/login`, open `/citizen/home`, and test real microphone audio for:
   - Pure Telugu (`te-IN`): `"మా ఊరిలో డ్రైనేజీ బ్లాక్ అయింది. మూడు రోజులుగా చెత్త కూడా తీసుకెళ్లలేదు."`
   - Pure English (`en-IN`): `"The streetlight on main road has been off for three days."`
   - Code-mixed Telugu-English (`auto` + `codemix`): `"మా streetలో drainage block అయింది, please send inspection."`
   - Confirm partial transcripts stream live, final transcript matches speech, TTS confirmation plays clearly, Replay works, and Draft pre-fills `/citizen/report` without auto-submitting.
