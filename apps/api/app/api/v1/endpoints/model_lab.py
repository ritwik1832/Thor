"""Admin-only FastAPI endpoints for Phase 10 THOR Model Lab."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import AuthenticatedUser, get_current_user
from app.model_lab.schemas import (
    ApproveModelRequest,
    DatasetSummary,
    EvaluationRun,
    ModelInventoryEntry,
    SubmitTuningRequest,
    TuningCapabilities,
    TuningJobRecord,
)
from app.model_lab.service import ModelLabService, get_model_lab_service

router = APIRouter(prefix="/model-lab", tags=["model-lab"])


def _require_admin(user: AuthenticatedUser) -> None:
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator role required for THOR Model Lab operations.",
        )


@router.get("/models", response_model=list[ModelInventoryEntry])
async def list_models(
    user: AuthenticatedUser = Depends(get_current_user),
    lab: ModelLabService = Depends(get_model_lab_service),
) -> list[ModelInventoryEntry]:
    _require_admin(user)
    return lab.list_models()


@router.get("/datasets", response_model=DatasetSummary)
async def get_datasets(
    user: AuthenticatedUser = Depends(get_current_user),
    lab: ModelLabService = Depends(get_model_lab_service),
) -> DatasetSummary:
    _require_admin(user)
    return lab.get_dataset_summary()


@router.post("/datasets/validate")
async def validate_datasets(
    user: AuthenticatedUser = Depends(get_current_user),
    lab: ModelLabService = Depends(get_model_lab_service),
) -> dict:
    _require_admin(user)
    return lab.validate_datasets()


@router.post("/evaluations/run", response_model=EvaluationRun)
async def run_evaluation(
    user: AuthenticatedUser = Depends(get_current_user),
    lab: ModelLabService = Depends(get_model_lab_service),
) -> EvaluationRun:
    _require_admin(user)
    return lab.run_evaluation()


@router.get("/evaluations/{eval_id}", response_model=EvaluationRun)
async def get_evaluation(
    eval_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    lab: ModelLabService = Depends(get_model_lab_service),
) -> EvaluationRun:
    _require_admin(user)
    ev = lab.get_evaluation(eval_id)
    if ev is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evaluation not found.")
    return ev


@router.get("/experiments")
async def list_experiments(
    user: AuthenticatedUser = Depends(get_current_user),
    lab: ModelLabService = Depends(get_model_lab_service),
) -> list[dict]:
    _require_admin(user)
    return lab.list_experiments()


@router.get("/tuning/capabilities", response_model=TuningCapabilities)
async def tuning_capabilities(
    user: AuthenticatedUser = Depends(get_current_user),
    lab: ModelLabService = Depends(get_model_lab_service),
) -> TuningCapabilities:
    _require_admin(user)
    return lab.tuning_capabilities()


@router.post("/tuning/dry-run", response_model=TuningJobRecord)
async def tuning_dry_run(
    payload: SubmitTuningRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    lab: ModelLabService = Depends(get_model_lab_service),
) -> TuningJobRecord:
    _require_admin(user)
    return lab.dry_run_tuning(task=payload.task)


@router.post("/tuning/prepare")
async def tuning_prepare(
    payload: SubmitTuningRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    lab: ModelLabService = Depends(get_model_lab_service),
) -> dict:
    _require_admin(user)
    return lab.prepare_tuning_jsonl(task=payload.task)


@router.post("/tuning/submit", response_model=TuningJobRecord)
async def tuning_submit(
    payload: SubmitTuningRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    lab: ModelLabService = Depends(get_model_lab_service),
) -> TuningJobRecord:
    _require_admin(user)
    job = lab.submit_tuning(task=payload.task, confirm_paid_job=payload.confirm_paid_job)
    if job.status == "blocked_by_safety_gate":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "message": "Training safety gate blocked submission.",
                "blockers": job.blockers,
            },
        )
    return job


@router.get("/tuning/jobs/{job_id}", response_model=TuningJobRecord)
async def get_tuning_job(
    job_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    lab: ModelLabService = Depends(get_model_lab_service),
) -> TuningJobRecord:
    _require_admin(user)
    job = lab.get_tuning_job(job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tuning job not found.")
    return job


@router.post("/models/{model_id}/approve", response_model=ModelInventoryEntry)
async def approve_model(
    model_id: str,
    payload: ApproveModelRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    lab: ModelLabService = Depends(get_model_lab_service),
) -> ModelInventoryEntry:
    _require_admin(user)
    m = lab.registry.approve(model_id, actor_id=str(user.id), notes=payload.notes)
    if m is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model not found.")
    return m


@router.post("/models/{model_id}/activate", response_model=ModelInventoryEntry)
async def activate_model(
    model_id: str,
    payload: ApproveModelRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    lab: ModelLabService = Depends(get_model_lab_service),
) -> ModelInventoryEntry:
    _require_admin(user)
    try:
        m = lab.registry.activate(model_id, actor_id=str(user.id), notes=payload.notes)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    if m is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model not found.")
    return m


@router.post("/models/rollback", response_model=ModelInventoryEntry)
async def rollback_model(
    component_type: str = "llm",
    user: AuthenticatedUser = Depends(get_current_user),
    lab: ModelLabService = Depends(get_model_lab_service),
) -> ModelInventoryEntry:
    _require_admin(user)
    m = lab.registry.rollback(
        component_type=component_type,
        actor_id=str(user.id),
        notes="Administrator rollback via Model Lab.",
    )
    if m is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No previous active model to roll back for '{component_type}'.",
        )
    return m
