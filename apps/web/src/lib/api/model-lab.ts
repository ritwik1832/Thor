import { apiRequest } from "@/lib/api/api-client";

export interface ModelInventoryEntry {
  model_id: string;
  model_name: string;
  component_type: string;
  provider: string;
  model_identifier: string;
  current_configuration: string;
  evaluation_status: string;
  fine_tuning_available: boolean;
  fine_tuning_notes: string;
  known_limitations: string[];
  status: string;
  deployment_status: string;
}

export interface DatasetSummary {
  dataset_name: string;
  version: string;
  sha256_hash: string;
  split_seed: number;
  total_examples: number;
  target_note: string;
  language_distribution: Record<string, number>;
  category_distribution: Record<string, number>;
  task_distribution: Record<string, number>;
  split_counts: Record<string, number>;
  leakage_free: boolean;
  pii_redacted: boolean;
  human_validated_count: number;
}

export interface EvaluationRun {
  evaluation_id: string;
  dataset_version: string;
  model_key: string;
  is_live_llm_eval: boolean;
  note: string;
  summary_metrics: Record<string, number>;
  results: Array<{
    task: string;
    language: string;
    sample_count: number;
    metrics: Record<string, number>;
    failures: Array<Record<string, unknown>>;
  }>;
}

export interface TuningCapabilities {
  provider: string;
  vertex_ai_tuning_configured: boolean;
  enable_fine_tuning_flag: boolean;
  allow_paid_tuning_jobs_flag: boolean;
  safety_gate_passed: boolean;
  blockers: string[];
  supported_tasks: string[];
  disallowed_tasks: string[];
}

export const modelLabApi = {
  models: (token: string, signal?: AbortSignal) =>
    apiRequest<ModelInventoryEntry[]>("/api/v1/model-lab/models", { token, signal }),
  datasets: (token: string, signal?: AbortSignal) =>
    apiRequest<DatasetSummary>("/api/v1/model-lab/datasets", { token, signal }),
  tuningCapabilities: (token: string, signal?: AbortSignal) =>
    apiRequest<TuningCapabilities>("/api/v1/model-lab/tuning/capabilities", { token, signal }),
  runEvaluation: (token: string) =>
    apiRequest<EvaluationRun>("/api/v1/model-lab/evaluations/run", { method: "POST", token }),
  dryRunTuning: (token: string) =>
    apiRequest<{ job_id: string; status: string; blockers: string[] }>(
      "/api/v1/model-lab/tuning/dry-run",
      { method: "POST", token, body: { task: "issue_understanding", confirm_paid_job: false } },
    ),
  approveModel: (token: string, modelId: string) =>
    apiRequest<ModelInventoryEntry>(`/api/v1/model-lab/models/${encodeURIComponent(modelId)}/approve`, {
      method: "POST",
      token,
      body: { notes: "Approved via THOR Model Lab UI" },
    }),
  activateModel: (token: string, modelId: string) =>
    apiRequest<ModelInventoryEntry>(`/api/v1/model-lab/models/${encodeURIComponent(modelId)}/activate`, {
      method: "POST",
      token,
      body: { notes: "Activated via THOR Model Lab UI" },
    }),
  rollback: (token: string, componentType = "llm") =>
    apiRequest<ModelInventoryEntry>(
      `/api/v1/model-lab/models/rollback?component_type=${encodeURIComponent(componentType)}`,
      { method: "POST", token },
    ),
};
