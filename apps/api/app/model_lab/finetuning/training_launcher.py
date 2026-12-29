"""Safe training launcher — NEVER executes paid jobs unless all gates pass."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from app.model_lab.config import ModelLabConfig
from app.model_lab.finetuning.gemini_tuning import (
    format_vertex_gemini_sft_jsonl,
    inspect_tuning_capabilities,
    validate_vertex_gemini_sft_jsonl,
)
from app.model_lab.schemas import DatasetExample, TuningJobRecord


def dry_run_tuning_job(
    examples: list[DatasetExample],
    config: ModelLabConfig,
    *,
    dataset_version: str,
) -> TuningJobRecord:
    """Validate dataset format & safety gates without invoking any billable training API."""
    caps = inspect_tuning_capabilities(config)
    lines = format_vertex_gemini_sft_jsonl(examples)
    validation = validate_vertex_gemini_sft_jsonl(lines)
    return TuningJobRecord(
        job_id=f"dryrun-{uuid.uuid4().hex[:8]}",
        provider=caps.provider,
        base_model=config.fine_tuning_base_model or "unset",
        dataset_version=dataset_version,
        dry_run=True,
        status="dry_run_validated" if validation["valid"] else "failed",
        safety_gate_passed=caps.safety_gate_passed,
        actual_training_executed=False,
        validation_summary=validation,
        blockers=caps.blockers,
        created_at=datetime.now(UTC),
    )


def submit_tuning_job(
    examples: list[DatasetExample],
    config: ModelLabConfig,
    *,
    dataset_version: str,
    confirm_paid_job: bool,
) -> TuningJobRecord:
    """Block paid training jobs unless EVERY safety gate & explicit confirmation passes."""
    caps = inspect_tuning_capabilities(config)
    blockers = list(caps.blockers)
    if not confirm_paid_job:
        blockers.append("confirm_paid_job must be explicitly true.")
    lines = format_vertex_gemini_sft_jsonl(examples)
    validation = validate_vertex_gemini_sft_jsonl(lines)
    if not validation["valid"]:
        blockers.append("Training JSONL validation failed.")
    if not validation["meets_recommended_volume"]:
        blockers.append(
            f"Dataset has {validation['line_count']} examples (Vertex AI recommends >=100)."
        )

    if blockers:
        return TuningJobRecord(
            job_id=f"blocked-{uuid.uuid4().hex[:8]}",
            provider=caps.provider,
            base_model=config.fine_tuning_base_model or "unset",
            dataset_version=dataset_version,
            dry_run=False,
            status="blocked_by_safety_gate",
            safety_gate_passed=False,
            actual_training_executed=False,
            validation_summary=validation,
            blockers=blockers,
            created_at=datetime.now(UTC),
        )

    # Even when gates pass, this sandbox launcher does NOT trigger cloud billing directly.
    return TuningJobRecord(
        job_id=f"manual-ready-{uuid.uuid4().hex[:8]}",
        provider=caps.provider,
        base_model=config.fine_tuning_base_model or "unset",
        dataset_version=dataset_version,
        dry_run=False,
        status="blocked_by_safety_gate",
        safety_gate_passed=True,
        actual_training_executed=False,
        validation_summary=validation,
        blockers=["Live Vertex AI submission requires operator GCP SDK invocation."],
        created_at=datetime.now(UTC),
    )
