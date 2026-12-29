"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowLeft, Download, RefreshCw, ShieldCheck, SlidersHorizontal } from "lucide-react";
import { RoleGuard } from "@/components/auth/role-guard";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { apiRequest } from "@/lib/api/api-client";
import { useAuth } from "@/lib/auth/auth-context";

interface DemoStatusResponse {
  govconnect_mode: string;
  is_simulated: boolean;
  services: Record<string, boolean>;
  checked_at: string;
}

function DemoControlContent() {
  const { accessToken } = useAuth();
  const [status, setStatus] = useState<DemoStatusResponse | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!accessToken) return;
    const controller = new AbortController();
    apiRequest<DemoStatusResponse>("/api/v1/demo-control/status", {
      token: accessToken,
      signal: controller.signal,
    })
      .then((res) => {
        if (!controller.signal.aborted) setStatus(res);
      })
      .catch((err) => {
        if (!controller.signal.aborted) {
          setError(err instanceof Error ? err.message : "Failed to load demo status.");
        }
      });
    return () => controller.abort();
  }, [accessToken]);

  async function handleReset() {
    if (!accessToken) return;
    try {
      const res = await apiRequest<{ reset_at: string; note: string }>(
        "/api/v1/demo-control/reset",
        { method: "POST", token: accessToken },
      );
      setMessage(res.note);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Demo reset failed.");
    }
  }

  async function handleExport() {
    if (!accessToken) return;
    try {
      const report = await apiRequest<Record<string, unknown>>(
        "/api/v1/demo-control/export-report",
        { token: accessToken },
      );
      const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "prajavoice-360-demo-report.json";
      a.click();
      URL.revokeObjectURL(url);
      setMessage("Exported honest demo readiness report JSON.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Export failed.");
    }
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
      <section className="thor-glass thor-gold-border rounded-3xl p-6 sm:p-8 space-y-3">
        <Link
          href="/thor/command-center"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#36C5F0] hover:underline"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          Back to THOR Command Centre
        </Link>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h1 className="flex items-center gap-2 font-[family-name:var(--font-display)] text-3xl font-bold text-[#F4F7FC]">
            <SlidersHorizontal className="h-7 w-7 text-[#E6B85C]" aria-hidden="true" />
            Hackathon Demo Control
          </h1>
          <Badge variant="gold">GOVCONNECT: {status?.govconnect_mode ?? "mock"}</Badge>
        </div>
        <p className="text-sm text-[#A9B8CC]">
          Protected administrator console to verify live service readiness, reset synthetic demo
          records cleanly, and export an honest readiness report.
        </p>
        {message && (
          <p className="rounded-lg border border-emerald-400/40 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-200">
            {message}
          </p>
        )}
        {error && (
          <p className="rounded-lg border border-red-400/40 bg-red-500/10 px-3 py-2 text-xs text-red-200">
            {error}
          </p>
        )}
      </section>

      <Card className="bg-[#14243A] space-y-4">
        <h2 className="flex items-center gap-2 text-lg font-bold text-[#F4F7FC]">
          <ShieldCheck className="h-5 w-5 text-[#36C5F0]" aria-hidden="true" />
          Service Readiness Matrix
        </h2>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          {status ? (
            Object.entries(status.services).map(([name, ok]) => (
              <div
                key={name}
                className="flex items-center justify-between rounded-xl border border-[#36C5F0]/20 bg-[#07111F]/65 px-3 py-2 text-xs"
              >
                <span className="font-mono text-[#F4F7FC]">{name}</span>
                <Badge variant={ok ? "success" : "neutral"} className="text-[10px]">
                  {ok ? "CONFIGURED" : "NOT SET"}
                </Badge>
              </div>
            ))
          ) : (
            <p className="text-xs text-[#A9B8CC]">Sign in as admin to inspect service status.</p>
          )}
        </div>
        <div className="flex flex-wrap gap-3 pt-2">
          <Button type="button" variant="outline" size="sm" onClick={() => void handleReset()}>
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            Reset Demo Dataset
          </Button>
          <Button type="button" variant="primary" size="sm" onClick={() => void handleExport()}>
            <Download className="h-4 w-4" aria-hidden="true" />
            Export Demo Report
          </Button>
        </div>
      </Card>
    </div>
  );
}

export default function DemoControlPage() {
  return (
    <AppShell>
      <RoleGuard allowedRoles={["admin"]} workspaceName="Hackathon Demo Control">
        <DemoControlContent />
      </RoleGuard>
    </AppShell>
  );
}
