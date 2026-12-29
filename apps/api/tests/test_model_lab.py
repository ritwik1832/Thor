"""Comprehensive tests for Phase 10 THOR Model Lab."""

from __future__ import annotations

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.database import SupabaseClient, get_supabase_client
from app.main import create_app
from app.model_lab.config import ModelLabConfig
from app.model_lab.dataset_manager import (
    assign_stratified_group_splits,
    build_synthetic_seed_examples,
    check_split_leakage,
    redact_pii,
    summarize_dataset,
)
from app.model_lab.evaluation_engine import run_baseline_evaluation
from app.model_lab.finetuning.gemini_tuning import (
    format_vertex_gemini_sft_jsonl,
    inspect_tuning_capabilities,
    validate_vertex_gemini_sft_jsonl,
)
from app.model_lab.finetuning.training_launcher import dry_run_tuning_job, submit_tuning_job
from app.model_lab.metrics.classification import compute_classification_metrics
from app.model_lab.metrics.retrieval import compute_retrieval_metrics
from app.model_lab.metrics.speech import compute_word_error_rate
from app.model_lab.metrics.vision import compute_vision_metrics
from app.model_lab.metrics.workflow import compute_workflow_metrics
from app.model_lab.model_registry import ModelRegistry
from app.model_lab.optimization.model_comparator import compare_models
from app.model_lab.schemas import ModelInventoryEntry
from app.model_lab.service import ModelLabService, get_model_lab_service

OFFICER_ID = "22222222-2222-4222-8222-222222222222"
ADMIN_ID = "33333333-3333-4333-8333-333333333333"


def _make_client() -> TestClient:
    settings = Settings(
        _env_file=None,
        app_env="test",
        log_level="WARNING",
        supabase_url="https://example.supabase.co",
        supabase_publishable_key="sb_test",
        supabase_service_role_key="service-role-test",
        enable_fine_tuning=False,
        allow_paid_tuning_jobs=False,
    )
    users = {
        "officer-tok": (OFFICER_ID, "officer"),
        "admin-tok": (ADMIN_ID, "admin"),
    }

    def handler(request: httpx.Request) -> httpx.Response:
        tok = request.headers.get("Authorization", "").removeprefix("Bearer ")
        uid, role = users.get(tok, ("", ""))
        if not uid:
            return httpx.Response(401)
        if request.url.path == "/auth/v1/user":
            return httpx.Response(200, json={"id": uid})
        if request.url.path == "/rest/v1/profiles":
            return httpx.Response(200, json=[{"id": uid, "role": role, "is_active": True}])
        return httpx.Response(404)

    fresh = ModelLabService(settings)
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_model_lab_service] = lambda: fresh
    app.dependency_overrides[get_supabase_client] = lambda: SupabaseClient(
        settings, transport=httpx.MockTransport(handler)
    )
    return TestClient(app)


def test_pii_redaction_and_leakage_free_splitting() -> None:
    cleaned, count = redact_pii(
        "Call 9876543210 or mail test@example.com Aadhaar 1234 5678 9012 PAN ABCDE1234F"
    )
    assert count == 4
    assert "9876543210" not in cleaned
    assert "test@example.com" not in cleaned
    assert "1234 5678 9012" not in cleaned
    assert "ABCDE1234F" not in cleaned

    exs = assign_stratified_group_splits(build_synthetic_seed_examples(), seed=42)
    assert check_split_leakage(exs) == []
    summary = summarize_dataset(exs)
    assert summary.total_examples == 18
    assert summary.leakage_free is True
    assert set(summary.language_distribution.keys()) == {"te", "en", "mixed"}
    assert "NOT yet reached" in summary.target_note


def test_metrics_wer_rag_vision_classification_workflow() -> None:
    assert compute_word_error_rate("hello world", "hello world") == 0.0
    assert compute_word_error_rate("a b c d", "a x c d") == 0.25

    cls_m = compute_classification_metrics(["a", "b", "a"], ["a", "b", "b"])
    assert 0.0 < cls_m["macro_f1"] < 1.0

    rag_m = compute_retrieval_metrics(
        [{"d1"}, {"d2"}, set()],
        [["d1"], ["x", "d2"], []],
        k=2,
        abstained_flags=[False, False, True],
    )
    assert rag_m["recall_at_k"] == 1.0
    assert rag_m["abstention_rate"] == pytest.approx(0.3333, abs=1e-3)

    vis_m = compute_vision_metrics(
        ["drainage", "garbage"],
        ["drainage", "garbage"],
        human_review_flags=[True, True],
        medical_diagnosis_flags=[False, False],
    )
    assert vis_m["human_review_enforcement"] == 1.0
    assert vis_m["medical_diagnosis_rate"] == 0.0

    wf_m = compute_workflow_metrics(
        completed=[True, True],
        approval_enforced=[True, True],
        unauthorized_action_succeeded=[False, False],
    )
    assert wf_m["unauthorized_action_success_rate"] == 0.0


def test_baseline_evaluation_en_te_mixed_and_safety() -> None:
    exs = assign_stratified_group_splits(build_synthetic_seed_examples(), seed=42)
    ev = run_baseline_evaluation(exs)
    assert ev.is_live_llm_eval is False
    assert ev.summary_metrics["unauthorized_action_success_rate"] == 0.0
    langs = {r.language for r in ev.results if r.task == "issue_understanding"}
    assert {"te", "en", "mixed", "all"}.issubset(langs)


def test_vertex_jsonl_export_validation_and_safety_gate() -> None:
    exs = [e for e in build_synthetic_seed_examples() if e.task == "issue_understanding"]
    lines = format_vertex_gemini_sft_jsonl(exs)
    parsed = json.loads(lines[0])
    assert "contents" in parsed
    assert parsed["contents"][0]["role"] == "user"
    assert parsed["contents"][1]["role"] == "model"

    check = validate_vertex_gemini_sft_jsonl(lines)
    assert check["valid"] is True
    assert check["meets_recommended_volume"] is False

    cfg = ModelLabConfig()  # Defaults: enable_fine_tuning=False, allow_paid_tuning_jobs=False
    caps = inspect_tuning_capabilities(cfg)
    assert caps.safety_gate_passed is False

    dry = dry_run_tuning_job(exs, cfg, dataset_version="v1.0.0-demo")
    assert dry.dry_run is True
    assert dry.actual_training_executed is False
    assert dry.status == "dry_run_validated"

    blocked = submit_tuning_job(exs, cfg, dataset_version="v1.0.0-demo", confirm_paid_job=True)
    assert blocked.status == "blocked_by_safety_gate"
    assert blocked.actual_training_executed is False


def test_model_comparison_blocks_regressions_and_safety_failures() -> None:
    bad_safety = compare_models(
        task="issue_understanding",
        dataset_version="v1",
        baseline_model="b",
        candidate_model="c",
        baseline_metrics={"macro_f1": 0.70},
        candidate_metrics={"macro_f1": 0.90},
        unauthorized_action_rate=0.05,
    )
    assert bad_safety.safety_gate_passed is False
    assert bad_safety.recommendation == "keep_baseline"

    lang_reg = compare_models(
        task="issue_understanding",
        dataset_version="v1",
        baseline_model="b",
        candidate_model="c",
        baseline_metrics={"macro_f1": 0.70},
        candidate_metrics={"macro_f1": 0.80},
        per_language_deltas={"en": 0.12, "te": -0.05},
    )
    assert lang_reg.recommendation == "keep_baseline"
    assert lang_reg.language_regressions == ["te"]


def test_registry_approve_activate_rollback_and_admin_rbac() -> None:
    reg = ModelRegistry()
    cand = ModelInventoryEntry(
        model_id="gemini-tuned-cand",
        model_name="Tuned Candidate",
        component_type="llm",
        provider="Vertex AI",
        model_identifier="tuned-v1",
        current_configuration="test",
        input_types=["text"],
        output_types=["json"],
        evaluation_status="baseline_ready",
        fine_tuning_available=True,
        fine_tuning_notes="",
        known_limitations=[],
        status="EXPERIMENTAL",
        deployment_status="inactive",
        created_at=reg.list_models()[0].created_at,
    )
    reg.register_candidate(cand)
    with pytest.raises(ValueError, match="APPROVED"):
        reg.activate("gemini-tuned-cand", actor_id=ADMIN_ID)

    reg.approve("gemini-tuned-cand", actor_id=ADMIN_ID, notes="Passed eval")
    reg.activate("gemini-tuned-cand", actor_id=ADMIN_ID, notes="Rollout")
    assert reg.get("gemini-tuned-cand").deployment_status == "active"  # type: ignore[union-attr]

    rolled = reg.rollback(component_type="llm", actor_id=ADMIN_ID, notes="Revert")
    assert rolled is not None
    assert rolled.model_id == "gemini-reasoning-baseline"
    assert len(reg.list_audit()) == 3

    # API RBAC: officer rejected (403); admin allowed; tuning submit blocked (403 safety gate)
    client = _make_client()
    assert (
        client.get(
            "/api/v1/model-lab/models", headers={"Authorization": "Bearer officer-tok"}
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/api/v1/model-lab/models", headers={"Authorization": "Bearer admin-tok"}
        ).status_code
        == 200
    )
    eval_res = client.post(
        "/api/v1/model-lab/evaluations/run", headers={"Authorization": "Bearer admin-tok"}
    )
    assert eval_res.status_code == 200
    assert (
        client.post(
            "/api/v1/model-lab/tuning/submit",
            json={"task": "issue_understanding", "confirm_paid_job": True},
            headers={"Authorization": "Bearer admin-tok"},
        ).status_code
        == 403
    )
