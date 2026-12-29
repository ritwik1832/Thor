"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowLeft, Cpu, Database, FlaskConical, ShieldAlert, ShieldCheck } from "lucide-react";
import { RoleGuard } from "@/components/auth/role-guard";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  modelLabApi,
  type DatasetSummary,
  type EvaluationRun,
  type ModelInventoryEntry,
  type TuningCapabilities,
} from "@/lib/api/model-lab";
import { useAuth } from "@/lib/auth/auth-context";

function ModelLabContent() {
  const { accessToken } = useAuth();
  const [models, setModels] = useState<ModelInventoryEntry[]>([]);
  const [dataset, setDataset] = useState<DatasetSummary | null>(null);
  const [caps, setCaps] = useState<TuningCapabilities | null>(null);
  const [evalRun, setEvalRun] = useState<EvaluationRun | null>(null);
  const [dryRunMsg, setDryRunMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!accessToken) return;
    const controller = new AbortController();
    Promise.all([
      modelLabApi.models(accessToken, controller.signal),
      modelLabApi.datasets(accessToken, controller.signal),
      modelLabApi.tuningCapabilities(accessToken, controller.signal),
    ])
      .then(([m, d, c]) => {
        if (controller.signal.aborted) return;
        setModels(m);
        setDataset(d);
        setCaps(c);
        setError(null);
      })
      .catch((err) => {
        if (controller.signal.aborted) return;
        setError(err instanceof Error ? err.message : "Failed to load Model Lab.");
      });
    return () => controller.abort();
  }, [accessToken]);

  async function handleRunEval() {
    if (!accessToken) return;
    try {
      const res = await modelLabApi.runEvaluation(accessToken);
      setEvalRun(res);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Evaluation failed.");
    }
  }

  async function handleDryRun() {
    if (!accessToken) return;
    try {
      const res = await modelLabApi.dryRunTuning(accessToken);
      setDryRunMsg(`Dry-run ${res.job_id}: ${res.status} (${res.blockers.length} blocker(s))`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Dry-run failed.");
    }
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
      <section className="thor-glass thor-gold-border rounded-3xl p-6 sm:p-8 space-y-3">
        <Link
          href="/thor/command-center"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#36C5F0] hover:underline"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          Back to THOR Command Centre
        </Link>
        <h1 className="font-[family-name:var(--font-display)] text-3xl font-bold text-[#F4F7FC]">
          THOR Model Lab
        </h1>
        <p className="max-w-3xl text-sm text-[#A9B8CC]">
          Evidence-based AI evaluation, versioned synthetic datasets, and strictly gated fine-tuning.
          Paid training jobs are disabled by default.
        </p>
        {error && (
          <p className="rounded-lg border border-red-400/40 bg-red-500/10 px-3 py-2 text-xs text-red-200">
            {error}
          </p>
        )}
      </section>

      {/* A. Model Overview & Registry */}
      <Card className="bg-[#14243A] space-y-4">
        <h2 className="flex items-center gap-2 text-xl font-bold text-[#F4F7FC]">
          <Cpu className="h-5 w-5 text-[#36C5F0]" aria-hidden="true" />
          Model Inventory &amp; Registry ({models.length})
        </h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
          {models.map((m) => (
            <div key={m.model_id} className="rounded-xl border border-[#36C5F0]/20 bg-[#07111F]/65 p-3 text-xs space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-[#F4F7FC]">{m.model_name}</span>
                <Badge variant={m.deployment_status === "active" ? "success" : "neutral"} className="text-[10px]">
                  {m.status}
                </Badge>
              </div>
              <p className="font-mono text-[11px] text-[#36C5F0]">{m.model_identifier}</p>
              <p className="text-[#A9B8CC]">{m.provider}</p>
              <p className="text-[11px] text-[#E6B85C]">
                Fine-tuning: {m.fine_tuning_available ? "Supported (gated)" : "Not applicable / managed"}
              </p>
            </div>
          ))}
        </div>
      </Card>

      {/* B. Dataset Manager & D. Fine-Tuning Safety Gate */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card className="bg-[#14243A] space-y-3">
          <h2 className="flex items-center gap-2 text-xl font-bold text-[#F4F7FC]">
            <Database className="h-5 w-5 text-[#E6B85C]" aria-hidden="true" />
            Dataset Manager
          </h2>
          {dataset ? (
            <div className="space-y-2 text-xs text-[#A9B8CC]">
              <p>
                Version: <strong className="font-mono text-[#F4F7FC]">{dataset.version}</strong> ·
                Examples: <strong className="text-[#36C5F0]">{dataset.total_examples}</strong>
              </p>
              <p>
                Leakage free: <strong className="text-[#F4F7FC]">{String(dataset.leakage_free)}</strong> ·
                PII redacted: <strong className="text-[#F4F7FC]">{String(dataset.pii_redacted)}</strong>
              </p>
              <p>Languages: {JSON.stringify(dataset.language_distribution)}</p>
              <p>Splits: {JSON.stringify(dataset.split_counts)}</p>
              <p className="italic text-[#E6B85C]">{dataset.target_note}</p>
            </div>
          ) : (
            <p className="text-xs text-[#A9B8CC]">Loading dataset metadata…</p>
          )}
        </Card>

        <Card className="bg-[#14243A] space-y-3">
          <h2 className="flex items-center gap-2 text-xl font-bold text-[#F4F7FC]">
            {caps?.safety_gate_passed ? (
              <ShieldCheck className="h-5 w-5 text-emerald-400" aria-hidden="true" />
            ) : (
              <ShieldAlert className="h-5 w-5 text-[#E6B85C]" aria-hidden="true" />
            )}
            Fine-Tuning Safety Gate
          </h2>
          <p className="text-xs text-[#A9B8CC]">
            Provider: <strong className="text-[#F4F7FC]">{caps?.provider ?? "checking…"}</strong>
          </p>
          {caps && caps.blockers.length > 0 && (
            <ul className="space-y-1 text-xs text-[#E6B85C]">
              {caps.blockers.slice(0, 5).map((b) => (
                <li key={b}>• {b}</li>
              ))}
            </ul>
          )}
          <div className="flex flex-wrap gap-2 pt-2">
            <Button type="button" variant="outline" size="sm" onClick={() => void handleDryRun()}>
              Run Safe Dry-Run
            </Button>
            <Button type="button" variant="gold" size="sm" disabled={!caps?.safety_gate_passed}>
              Submit Paid Training (Locked)
            </Button>
          </div>
          {dryRunMsg && <p className="font-mono text-xs text-[#36C5F0]">{dryRunMsg}</p>}
        </Card>
      </div>

      {/* C. Evaluation Centre */}
      <Card className="bg-[#14243A] space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 text-xl font-bold text-[#F4F7FC]">
            <FlaskConical className="h-5 w-5 text-[#36C5F0]" aria-hidden="true" />
            Baseline Evaluation Centre
          </h2>
          <Button type="button" variant="primary" size="sm" onClick={() => void handleRunEval()}>
            Run Deterministic Baseline Evaluation
          </Button>
        </div>
        {evalRun && (
          <div className="space-y-3 text-xs">
            <p className="text-[#A9B8CC]">{evalRun.note}</p>
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {evalRun.results.map((r) => (
                <div
                  key={`${r.task}-${r.language}`}
                  className="rounded-xl border border-[#36C5F0]/20 bg-[#07111F]/65 p-3 space-y-1"
                >
                  <p className="font-semibold text-[#F4F7FC]">
                    {r.task} ({r.language}, n={r.sample_count})
                  </p>
                  <p className="font-mono text-[11px] text-[#36C5F0]">
                    {JSON.stringify(r.metrics)}
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}

export default function ModelLabPage() {
  return (
    <AppShell>
      <RoleGuard allowedRoles={["admin"]} workspaceName="THOR Model Lab">
        <ModelLabContent />
      </RoleGuard>
    </AppShell>
  );
}
