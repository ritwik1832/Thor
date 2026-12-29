"""Configuration & safety-gate settings for THOR Model Lab."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.config import Settings


@dataclass(frozen=True)
class ModelLabConfig:
    enable_fine_tuning: bool = False
    allow_paid_tuning_jobs: bool = False
    fine_tuning_provider: str | None = None
    fine_tuning_base_model: str | None = None
    training_dataset_uri: str | None = None
    validation_dataset_uri: str | None = None
    cloud_project_id: str | None = None
    cloud_region: str | None = None
    cloud_storage_bucket: str | None = None
    default_split_seed: int = 42
    train_ratio: float = 0.70
    val_ratio: float = 0.15
    test_ratio: float = 0.15

    @classmethod
    def from_settings(cls, settings: Settings | None) -> ModelLabConfig:
        if settings is None:
            return cls()
        return cls(
            enable_fine_tuning=settings.enable_fine_tuning,
            allow_paid_tuning_jobs=settings.allow_paid_tuning_jobs,
            fine_tuning_provider=(settings.fine_tuning_provider or "").strip() or None,
            fine_tuning_base_model=(settings.fine_tuning_base_model or "").strip() or None,
            training_dataset_uri=(settings.training_dataset_uri or "").strip() or None,
            validation_dataset_uri=(settings.validation_dataset_uri or "").strip() or None,
            cloud_project_id=(settings.cloud_project_id or "").strip() or None,
            cloud_region=(settings.cloud_region or "").strip() or None,
            cloud_storage_bucket=(settings.cloud_storage_bucket or "").strip() or None,
        )
