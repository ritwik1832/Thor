"""Official Vertex AI Gemini SFT capability check & JSONL formatter."""

from __future__ import annotations

import json

from app.model_lab.config import ModelLabConfig
from app.model_lab.schemas import DatasetExample, TuningCapabilities

SUPPORTED_SFT_TASKS = [
    "issue_understanding",
    "department_routing_text_classification",
    "structured_output_formatting",
]
DISALLOWED_SFT_TASKS = [
    "geographic_jurisdiction_boundaries",
    "changing_government_rules_rag",
    "human_approval_decisions",
    "citizen_consent_enforcement",
]


def inspect_tuning_capabilities(config: ModelLabConfig) -> TuningCapabilities:
    """Honestly inspect whether paid Vertex AI Gemini tuning is permitted & configured."""
    blockers: list[str] = []
    if not config.enable_fine_tuning:
        blockers.append("ENABLE_FINE_TUNING is false (safety gate locked).")
    if not config.allow_paid_tuning_jobs:
        blockers.append("ALLOW_PAID_TUNING_JOBS is false (paid jobs blocked).")
    if not config.fine_tuning_provider:
        blockers.append("FINE_TUNING_PROVIDER is not configured.")
    if not config.fine_tuning_base_model:
        blockers.append("FINE_TUNING_BASE_MODEL is not configured.")
    if not config.cloud_project_id:
        blockers.append("CLOUD_PROJECT_ID (GCP Vertex AI project) is not configured.")
    if not config.cloud_region:
        blockers.append("CLOUD_REGION is not configured.")
    if not config.cloud_storage_bucket:
        blockers.append("CLOUD_STORAGE_BUCKET (GCS gs:// bucket) is not configured.")
    if not config.training_dataset_uri or not config.training_dataset_uri.startswith("gs://"):
        blockers.append("TRAINING_DATASET_URI must be a valid gs:// GCS URI.")
    if not config.validation_dataset_uri or not config.validation_dataset_uri.startswith("gs://"):
        blockers.append("VALIDATION_DATASET_URI must be a valid gs:// GCS URI.")

    vertex_ok = bool(
        config.cloud_project_id and config.cloud_region and config.cloud_storage_bucket
    )
    return TuningCapabilities(
        provider=config.fine_tuning_provider or "vertex_ai_gemini (unconfigured)",
        vertex_ai_tuning_configured=vertex_ok,
        enable_fine_tuning_flag=config.enable_fine_tuning,
        allow_paid_tuning_jobs_flag=config.allow_paid_tuning_jobs,
        safety_gate_passed=(len(blockers) == 0),
        blockers=blockers,
        supported_tasks=SUPPORTED_SFT_TASKS,
        disallowed_tasks=DISALLOWED_SFT_TASKS,
        jsonl_format_reference=(
            "https://cloud.google.com/vertex-ai/generative-ai/docs/models/"
            "gemini-supervised-tuning-prepare"
        ),
    )


def format_vertex_gemini_sft_jsonl(
    examples: list[DatasetExample],
    *,
    system_instruction: str = (
        "Extract civic complaint issues into validated JSON preserving Telugu/English context."
    ),
) -> list[str]:
    """Export examples into official Vertex AI Gemini SFT JSONL format.

    Schema:
      {"systemInstruction": {"parts": [{"text": ...}]},
       "contents": [{"role": "user", "parts": [{"text": ...}]},
                    {"role": "model", "parts": [{"text": ...}]}]}
    """
    lines: list[str] = []
    for ex in examples:
        record = {
            "systemInstruction": {"parts": [{"text": system_instruction}]},
            "contents": [
                {"role": "user", "parts": [{"text": ex.input_text}]},
                {
                    "role": "model",
                    "parts": [{"text": json.dumps(ex.expected_output, ensure_ascii=False)}],
                },
            ],
        }
        lines.append(json.dumps(record, ensure_ascii=False))
    return lines


def validate_vertex_gemini_sft_jsonl(lines: list[str]) -> dict:
    """Validate every JSONL line conforms to Vertex AI Gemini `user`/`model` structure."""
    errors: list[str] = []
    for idx, line in enumerate(lines, start=1):
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            errors.append(f"Line {idx}: invalid JSON.")
            continue
        contents = obj.get("contents")
        if not isinstance(contents, list) or len(contents) < 2:
            errors.append(f"Line {idx}: `contents` must be a list of >=2 role messages.")
            continue
        roles = [c.get("role") for c in contents if isinstance(c, dict)]
        if any(r not in ("user", "model") for r in roles):
            errors.append(f"Line {idx}: invalid role (allowed: 'user', 'model').")
        if roles[0] != "user" or roles[-1] != "model":
            errors.append(f"Line {idx}: must start with 'user' and end with 'model'.")
        for msg in contents:
            if not isinstance(msg.get("parts"), list) or not msg["parts"]:
                errors.append(f"Line {idx}: every message must include non-empty `parts`.")
    return {
        "valid": len(errors) == 0,
        "line_count": len(lines),
        "recommended_minimum": 100,
        "meets_recommended_volume": len(lines) >= 100,
        "errors": errors,
    }
