"""Unified THOR Model Lab orchestrating service."""

from __future__ import annotations

from functools import lru_cache

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.model_lab.config import ModelLabConfig
from app.model_lab.dataset_manager import (
    assign_stratified_group_splits,
    build_synthetic_seed_examples,
    check_split_leakage,
    summarize_dataset,
)
from app.model_lab.evaluation_engine import run_baseline_evaluation
from app.model_lab.finetuning.gemini_tuning import (
    format_vertex_gemini_sft_jsonl,
    inspect_tuning_capabilities,
    validate_vertex_gemini_sft_jsonl,
)
from app.model_lab.finetuning.training_launcher import dry_run_tuning_job, submit_tuning_job
from app.model_lab.model_registry import ModelRegistry
from app.model_lab.schemas import (
    DatasetExample,
    DatasetSummary,
    DeploymentAuditEntry,
    EvaluationRun,
    ModelInventoryEntry,
    TaskName,
    TuningCapabilities,
    TuningJobRecord,
)


class ModelLabService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings
        self.config = ModelLabConfig.from_settings(settings)
        self.registry = ModelRegistry(settings)
        self._examples: list[DatasetExample] = assign_stratified_group_splits(
            build_synthetic_seed_examples(),
            seed=self.config.default_split_seed,
        )
        self._evaluations: dict[str, EvaluationRun] = {}
        self._tuning_jobs: dict[str, TuningJobRecord] = {}
        self._experiments: list[dict] = []

    def list_models(self) -> list[ModelInventoryEntry]:
        return self.registry.list_models()

    def get_dataset_summary(self) -> DatasetSummary:
        return summarize_dataset(self._examples, split_seed=self.config.default_split_seed)

    def validate_datasets(self) -> dict:
        leakage = check_split_leakage(self._examples)
        jsonl_lines = format_vertex_gemini_sft_jsonl(
            [e for e in self._examples if e.task == "issue_understanding"]
        )
        fmt_check = validate_vertex_gemini_sft_jsonl(jsonl_lines)
        return {
            "summary": self.get_dataset_summary().model_dump(mode="json"),
            "leakage_groups": leakage,
            "vertex_jsonl_validation": fmt_check,
        }

    def run_evaluation(self, *, model_key: str = "deterministic-baseline-v1") -> EvaluationRun:
        ev = run_baseline_evaluation(self._examples, model_key=model_key)
        self._evaluations[ev.evaluation_id] = ev
        self._experiments.append(
            {
                "experiment_id": f"exp-{ev.evaluation_id}",
                "evaluation_id": ev.evaluation_id,
                "model_key": model_key,
                "dataset_version": ev.dataset_version,
                "summary_metrics": ev.summary_metrics,
                "created_at": ev.created_at.isoformat(),
            }
        )
        return ev

    def get_evaluation(self, eval_id: str) -> EvaluationRun | None:
        return self._evaluations.get(eval_id)

    def list_experiments(self) -> list[dict]:
        return list(self._experiments)

    def tuning_capabilities(self) -> TuningCapabilities:
        return inspect_tuning_capabilities(self.config)

    def prepare_tuning_jsonl(self, task: TaskName = "issue_understanding") -> dict:
        subset = [e for e in self._examples if e.task == task and e.split == "train"]
        if not subset:
            subset = [e for e in self._examples if e.task == task]
        lines = format_vertex_gemini_sft_jsonl(subset)
        validation = validate_vertex_gemini_sft_jsonl(lines)
        return {
            "task": task,
            "example_count": len(lines),
            "validation": validation,
            "sample_line": lines[0] if lines else None,
        }

    def dry_run_tuning(self, task: TaskName = "issue_understanding") -> TuningJobRecord:
        subset = [e for e in self._examples if e.task == task]
        job = dry_run_tuning_job(subset, self.config, dataset_version="v1.0.0-demo")
        self._tuning_jobs[job.job_id] = job
        return job

    def submit_tuning(
        self,
        *,
        task: TaskName = "issue_understanding",
        confirm_paid_job: bool = False,
    ) -> TuningJobRecord:
        subset = [e for e in self._examples if e.task == task]
        job = submit_tuning_job(
            subset,
            self.config,
            dataset_version="v1.0.0-demo",
            confirm_paid_job=confirm_paid_job,
        )
        self._tuning_jobs[job.job_id] = job
        return job

    def get_tuning_job(self, job_id: str) -> TuningJobRecord | None:
        return self._tuning_jobs.get(job_id)

    def list_deployment_audit(self) -> list[DeploymentAuditEntry]:
        return self.registry.list_audit()


@lru_cache(maxsize=1)
def _cached_lab() -> ModelLabService:
    return ModelLabService(get_settings())


def get_model_lab_service(settings: Settings = Depends(get_settings)) -> ModelLabService:
    lab = _cached_lab()
    lab.settings = settings
    lab.config = ModelLabConfig.from_settings(settings)
    return lab
