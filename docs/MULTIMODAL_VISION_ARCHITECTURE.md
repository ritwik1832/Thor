# Multimodal Vision & Environmental Risk Intelligence (Phase 8)

## Design Principles
1. **Strictly optional photos:** Voice-only complaint registration always remains fully functional. Citizens are never required to capture photos or upload PDF/DOCX documents.
2. **Official SDK only:** Uses `google-genai` (`types.Part.from_bytes`) with `VISION_MODEL` (falling back to `GEMINI_MODEL` when unset). Never uses deprecated SDKs or hardcoded model strings.
3. **Security & EXIF privacy:**
   - Binary magic-byte validation + Pillow `verify()` decode (rejects spoofed PDFs/HTML/scripts).
   - Enforces file-size (`max_file_bytes = 8 MiB`), pixel dimensions (`64..4096px`), and decompression-bomb limits (`16 MP`).
   - Normalizes orientation via `ImageOps.exif_transpose()`.
   - Re-encodes clean pixel buffers so **all EXIF metadata — including embedded GPS — is stripped**.
   - Generates UUID4-only filenames & Storage object keys (`{owner_id}/{complaint_id}/{uuid4}.{ext}`).
4. **Honest uncertainty:**
   - Model scores are explicitly labeled `estimated_model_score` (uncalibrated), never presented as scientifically calibrated probabilities.
   - Daylight streetlight images explicitly carry the limitation that nighttime operation cannot be verified.
   - Visual outputs never claim subterranean blockage causes, confirmed water contamination, medical diagnoses, or disease outbreaks.
   - Environmental signals reuse Agent 5 (`apps/api/app/agents/public_health_risk.py`) with `human_review_required = True`.

## API Endpoints (`apps/api/app/api/v1/endpoints/vision.py`)
- `GET /api/v1/vision/status` — Honest readiness check (`configured`, `vision_model`, `photos_required: false`, supported formats).
- `POST /api/v1/vision/validate-image` — Authenticated upload validation + EXIF/GPS stripping + safe UUID Storage key.
- `POST /api/v1/vision/analyze` — Authenticated multimodal analysis; returns `503` honestly if Gemini Vision is unconfigured.
- `POST /api/v1/vision/compare` — Officer/admin before-and-after evidence comparison (`can_mark_resolved` requires explicit `officer_confirmed = true`).

## Database Migration
`infra/supabase/migrations/20261229001000_vision_assessments.sql` adds `public.vision_assessments` with RLS enabled and CHECK constraints locking `exif_stripped = true`, `confidence_label = 'estimated_model_score'`, `human_review_required = true`, `is_medical_diagnosis = false`, and `declares_outbreak = false`.

## Prompt Truncation Note
The Phase 8 specification ended inside Section 7 at `- Generate safe`; the remainder of secure processing was completed following `AGENTS.md` security conventions (safe UUID filenames/object keys, resize/re-encode, EXIF/GPS stripping, before/after comparison, API endpoints, optional frontend capture, tests, and docs).
