# Known Limitations (Honest Disclosure)

1. **Remote Supabase migrations pending:** Migrations `000100`–`001200` have not been pushed remotely (`/rest/v1/departments` returns HTTP 404).
2. **In-memory state for hackathon modules:** `voice_assistant`, `community`, `monitoring`, `govconnect` mock, and `model_lab` currently use in-memory stores pending remote DB wiring.
3. **Government portal APIs unavailable:** Puramithra, MeeKosam, CPGRAMS, and Health Department run strictly in local `mock` / assisted mode (`DEMO-...` IDs, never official registrations).
4. **Gemini API key error:** Live `google-genai` probe previously returned `ClientError` (`GEMINI_API_KEY` needs verification/rotation).
5. **Sarvam TTS speakers unset:** `SARVAM_TTS_TELUGU_SPEAKER` and `SARVAM_TTS_ENGLISH_SPEAKER` are empty; live TTS playback requires valid `<name>_<lang>_<style>` IDs.
6. **Live human speech WER pending:** Consented Telugu/English audio test sets have not yet been recorded.
7. **Deferred `pgvector` dimension:** Embedding dimension awaits model confirmation; duplicate detection uses `lexical_fallback` when embeddings are absent.
8. **Official GIS polygons unavailable:** Jurisdiction resolution reports `boundary_unavailable` rather than fabricating boundaries.
9. **Fine-tuning unexecuted:** Paid Vertex AI tuning is locked (`ENABLE_FINE_TUNING=false`, `ALLOW_PAID_TUNING_JOBS=false`); seed dataset has 18 synthetic examples (below recommended 100+).
