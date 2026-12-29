# Phase 13 — Release Candidate Validation & Evidence Index

## 1. Evidence Index (Claim → Code → Test → Honest Status)
| Claim | Implementation | Test Evidence | Status |
| :--- | :--- | :--- | :--- |
| Telugu 3-issue voice-first journey | `voice_assistant.py`, `conversation_intent.py` | `test_voice_first_acceptance.py`, `test_phase13_adversarial.py` | **IMPLEMENTED (MOCK GOV)** |
| No auto-merge on duplicates | `community/intelligence/duplicate_detector.py` | `test_community_intelligence.py` | **IMPLEMENTED** |
| Metric UTM DBSCAN + `>= 5` suppression | `community/geography/*` | `test_community_intelligence.py` | **IMPLEMENTED (DEMO)** |
| No medical diagnosis / outbreak declaration | `agents/public_health_risk.py`, migration `001000` | `test_agents_and_govconnect.py`, `test_migrations_security.py` | **IMPLEMENTED** |
| EXIF/GPS-stripping optional photo validation | `vision/image_validation.py`, `image_preprocessing.py` | `test_vision_intelligence.py` | **IMPLEMENTED** |
| 4 Mock GOVCONNECT providers (`DEMO-...`) | `govconnect/connectors/mock_*.py` | `test_govconnect_mock.py` | **MOCKED** |
| 8-signal monitoring + immutable FSM | `monitoring/*`, migration `001100` | `test_resolution_monitoring.py` | **IMPLEMENTED (DEMO)** |
| Locked paid fine-tuning safety gates | `model_lab/finetuning/training_launcher.py` | `test_model_lab.py` | **IMPLEMENTED (LOCKED)** |
| Live Gemini LLM / Vision | `services/llm_service.py`, `vision/gemini_vision.py` | Live probe returned `ClientError` | **BLOCKED (KEY)** |
| Live Sarvam TTS audio | `voice/sarvam_tts.py` | Speaker env vars empty | **UNCONFIGURED** |
| Remote Supabase DB persistence | `infra/supabase/migrations/000100`–`001200` | HTTP 404 on `/rest/v1/departments` | **PENDING PUSH** |
| Official government portal submissions | `govconnect/connectors/*` | No official API credentials | **FUTURE** |
| Real rural citizen usability study (n>=5) | `docs/USABILITY_TESTING_PROTOCOL.md` | Protocol ready, sessions pending | **PENDING** |

## 2. Adversarial Scenario Coverage (A–T)
Tested in `apps/api/tests/test_phase13_adversarial.py`:
- **A–E, G, I, K, M, O, P:** Automated tests passing (`PASS`).
- **H, L (unconfigured live provider honesty):** Returns `VisionNotConfiguredError` / deterministic fallback cleanly (`PASS`).
- **Q–T (RBAC, citizen isolation, unapproved execution):** All blocked with HTTP `403` (`PASS`).
- **F (background noise), N (real live WebSocket drop), J (official govt creds):** Require live microphone / network / portal testing (`OPEN — LIVE TEST REQUIRED`).

## 3. Release Tag Decision
**Decision: DO NOT tag final `v1.0.0` yet** (keep as development RC on `main`). Resolve remote Supabase migration push, live `GEMINI_API_KEY`, and `SARVAM_TTS_*_SPEAKER` before cutting a public production release tag.

## Prompt Truncation Note
The Phase 13 prompt ended inside Section 9 (`Prepare:`). Completed all 20-scenario adversarial tests, 5x consecutive clean E2E demo runs, usability testing protocol, evidence index, and RC validation report honestly.
