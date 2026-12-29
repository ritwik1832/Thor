# PRAJAVOICE 360 — Sarvam AI Configuration Guide

Official References:
- Realtime Streaming STT: https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/realtime-streaming
- Text-to-Speech REST API: https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/rest-api

## Backend Environment Variables (`apps/api/.env`)

```env
SARVAM_API_KEY=<backend-only-key>
SARVAM_DEFAULT_LANGUAGE=te-IN
SARVAM_STT_MODEL=saaras:v4
SARVAM_STT_STREAM_TYPE=fast
SARVAM_STT_MODE=codemix
SARVAM_TTS_MODEL=bulbul:v4-flash
SARVAM_TTS_TELUGU_SPEAKER=<valid_v4_telugu_persona_id>
SARVAM_TTS_ENGLISH_SPEAKER=<valid_v4_english_persona_id>
```

> **Important (`bulbul:v4-flash` speakers):**
> Bare legacy `bulbul:v3` speaker names (such as `shubh`) are **rejected** by `bulbul:v4-flash`.
> Choose valid `<name>_<language>_<style>` persona IDs from the official Sarvam voice catalog for Telugu (`te-IN`) and English (`en-IN`). PRAJAVOICE 360 intentionally **never guesses** speaker IDs.

## Verify Readiness

Check the non-secret readiness endpoint:
```http
GET http://localhost:8000/api/v1/voice/status
```
Expected fields include `stt_configured`, `tts_configured`, `telugu_speaker_configured`, `english_speaker_configured`, `target_sample_rate: 16000`, `chunk_ms: 100`, and `raw_audio_stored: false`.

## Common Errors

| Error Code / HTTP | Meaning | Fix |
|---|---|---|
| `invalid_api_key` | Sarvam returned 401/403 | Verify `SARVAM_API_KEY` in `apps/api/.env`. |
| `speaker_not_configured` (503) | Speaker env var is blank | Set `SARVAM_TTS_TELUGU_SPEAKER` / `SARVAM_TTS_ENGLISH_SPEAKER`. |
| `invalid_speaker` (400) | Legacy v3 bare name used | Use a `<name>_<language>_<style>` v4 persona ID. |
| `quota_unavailable` (429) | Provider quota exhausted | Check Sarvam dashboard credits or retry later. |
| `idle_timeout` | 30s without client messages | Restart the voice session or use manual text input. |
| `permission_denied` | Browser blocked mic | Allow microphone access or type the complaint manually. |
