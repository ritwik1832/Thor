"""Typed Pydantic schemas for THOR Model Lab."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ModelLifecycleStatus = Literal[
    "BASELINE",
    "EXPERIMENTAL",
    "EVALUATED",
    "APPROVED",
    "ACTIVE",
    "REJECTED",
    "ROLLED_BACK",
]
LanguageTag = Literal["te", "en", "mixed"]
SplitName = Literal["train", "validation", "test"]
TaskName = Literal[
    "issue_understanding",
    "department_routing",
    "duplicate_detection",
    "rag_retrieval",
    "resolution_monitoring",
    "vision_safety",
    "agent_workflow",
]


class ModelInventoryEntry(BaseModel):
    model_id: str
    model_name: str
    component_type: Literal["llm", "embedding", "vision", "stt", "tts", "agent"]
    provider: str
    model_identifier: str
    current_configuration: str
    input_types: list[str]
    output_types: list[str]
    evaluation_status: Literal["baseline_ready", "not_evaluated_live", "deferred"]
    fine_tuning_available: bool
    fine_tuning_notes: str
    known_limitations: list[str]
    status: ModelLifecycleStatus = "BASELINE"
    deployment_status: Literal["active", "inactive", "shadow", "rolled_back"] = "active"
    dataset_version: str | None = None
    experiment_id: str | None = None
    evaluation_scores: dict[str, float] = Field(default_factory=dict)
    created_at: datetime


class DatasetExample(BaseModel):
    example_id: str
    dataset_version: str
    task: TaskName
    input_text: str
    expected_output: dict[str, Any]
    language: LanguageTag
    category: str
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    label_source: str = "synthetic_manual_review_pending"
    human_validated: bool = False
    consent_status: Literal["synthetic", "consented_anonymized"] = "synthetic"
    group_key: str
    split: SplitName | None = None


class DatasetSummary(BaseModel):
    dataset_name: str
    version: str
    sha256_hash: str
    split_seed: int
    total_examples: int
    target_note: str
    language_distribution: dict[str, int]
    category_distribution: dict[str, int]
    task_distribution: dict[str, int]
    split_counts: dict[str, int]
    leakage_free: bool
    pii_redacted: bool
    human_validated_count: int


class EvaluationTaskResult(BaseModel):
    task: str
    language: Literal["te", "en", "mixed", "all"]
    sample_count: int
    metrics: dict[str, float]
    failures: list[dict[str, Any]] = Field(default_factory=list)


class EvaluationRun(BaseModel):
    evaluation_id: str
    dataset_version: str
    model_key: str
    results: list[EvaluationTaskResult]
    summary_metrics: dict[str, float]
    is_live_llm_eval: bool = False
    note: str
    created_at: datetime


class ModelComparisonReport(BaseModel):
    task: str
    dataset_version: str
    baseline_model: str
    candidate_model: str
    baseline_metrics: dict[str, float]
    candidate_metrics: dict[str, float]
    deltas: dict[str, float]
    language_regressions: list[str]
    safety_gate_passed: bool
    safety_checks: dict[str, bool]
    recommendation: Literal["approve_candidate", "keep_baseline", "needs_more_data"]
    rationale: str


class TuningCapabilities(BaseModel):
    provider: str
    vertex_ai_tuning_configured: bool
    enable_fine_tuning_flag: bool
    allow_paid_tuning_jobs_flag: bool
    safety_gate_passed: bool
    blockers: list[str]
    supported_tasks: list[str]
    disallowed_tasks: list[str]
    jsonl_format_reference: str


class TuningJobRecord(BaseModel):
    job_id: str
    provider: str
    base_model: str
    dataset_version: str
    dry_run: bool
    status: Literal[
        "dry_run_validated",
        "blocked_by_safety_gate",
        "submitted",
        "failed",
    ]
    safety_gate_passed: bool
    actual_training_executed: bool = False
    validation_summary: dict[str, Any] = Field(default_factory=dict)
    blockers: list[str] = Field(default_factory=list)
    created_at: datetime


class DeploymentAuditEntry(BaseModel):
    audit_id: str
    model_id: str
    action: Literal["approved", "activated", "rolled_back", "rejected"]
    previous_active_model_id: str | None = None
    actor_id: str
    notes: str
    occurred_at: datetime


class ApproveModelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    notes: str = Field(default="", max_length=500)


class SubmitTuningRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task: TaskName = "issue_understanding"
    dataset_version: str = "v1.0.0-demo"
    confirm_paid_job: bool = False
