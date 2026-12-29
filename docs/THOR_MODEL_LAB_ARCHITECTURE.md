# THOR Model Lab Architecture (Phase 10)

## Purpose
`apps/api/app/model_lab/` provides reproducible AI evaluation, versioned synthetic dataset management, PII redaction, model inventory/registry, formal baseline-vs-candidate comparison, and strictly gated fine-tuning workflows.

## Safety Guarantees
- **Zero fabricated metrics:** Live Gemini, Vision, and Sarvam STT WER benchmarks are clearly separated from deterministic baseline evaluation (`is_live_llm_eval: false`).
- **Paid training locked by default:** `ENABLE_FINE_TUNING=false` and `ALLOW_PAID_TUNING_JOBS=false`.
- **Admin-only API & UI:** Every `/api/v1/model-lab/*` endpoint and `/thor/model-lab` requires `admin` role.
- **No model secrets in DB:** Credentials stay exclusively in backend environment variables.
