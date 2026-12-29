"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  Activity,
  Bot,
  GitBranch,
  HeartPulse,
  MapPin,
  ShieldCheck,
  Sparkles,
  Zap,
} from "lucide-react";
import { RoleGuard } from "@/components/auth/role-guard";
import { AppShell } from "@/components/layout/app-shell";
import { GovConnectPanel } from "@/components/thor/govconnect-panel";
import { Badge } from "@/components/ui/badge";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { api } from "@/lib/api/endpoints";
import { MISSING_BACKEND_ENDPOINTS } from "@/lib/api/missing-endpoints";
import type { Complaint, HealthResponse } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/auth-context";
import { PLANNED_THOR_AGENTS } from "@/lib/constants/civic";
import { useLocale } from "@/lib/i18n/locale-context";

function ThorCommandContent() {
  const { t } = useLocale();
  const { accessToken } = useAuth();
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [complaints, setComplaints] = useState<Complaint[]>([]);

  useEffect(() => {
    const controller = new AbortController();
    api
      .getHealth(controller.signal)
      .then((res) => setHealth(res))
      .catch(() => setHealth(null));

    if (accessToken) {
      api
        .listComplaints(accessToken, 50, 0, controller.signal)
        .then((rows) => setComplaints(rows))
        .catch(() => setComplaints([]));
    }
    return () => controller.abort();
  }, [accessToken]);

  const multiIssueCount = complaints.filter((c) => c.issues.length > 1).length;
  const highRiskCount = complaints.filter((c) =>
    ["high", "critical"].includes(c.priority),
  ).length;

  return (
    <div className="relative overflow-hidden">
      <div aria-hidden="true" className="storm-grid pointer-events-none absolute inset-0 opacity-45" />
      <div className="relative mx-auto max-w-7xl space-y-8 px-4 py-8 sm:px-6 lg:px-8">
        {/* Command Banner */}
        <section className="thor-glass thor-gold-border rounded-3xl p-6 sm:p-8">
          <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
            <div>
              <Badge variant="gold" className="mb-3">
                <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{t.thor.eyebrow}</span>
              </Badge>
              <h1 className="font-[family-name:var(--font-display)] text-3xl font-bold tracking-tight text-[#F4F7FC] sm:text-4xl">
                {t.thor.title}
              </h1>
              <p className="mt-2 max-w-2xl text-sm leading-relaxed text-[#A9B8CC] sm:text-base">
                {t.thor.subtitle}
              </p>
            </div>
            <div className="flex flex-col gap-2 text-xs">
              <Badge variant={health?.status === "ok" ? "success" : "offline"}>
                <Activity className="h-3.5 w-3.5" aria-hidden="true" />
                <span>
                  API: {health?.status === "ok" ? `Online (${health.version})` : "Offline"}
                </span>
              </Badge>
              <Badge variant="neutral">
                DB: {health?.integrations.database_status ?? "unknown"}
              </Badge>
              <Badge variant="gold">
                <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Human Approval Required</span>
              </Badge>
            </div>
          </div>
        </section>

        {/* A. Agent Network Panel */}
        <section className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 font-[family-name:var(--font-display)] text-2xl font-bold text-[#F4F7FC]">
              <Bot className="h-6 w-6 text-[#36C5F0]" aria-hidden="true" />
              <span>{t.thor.agentNetworkTitle}</span>
            </h2>
            <Badge variant="neutral">{t.thor.notConnectedBadge}</Badge>
          </div>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {PLANNED_THOR_AGENTS.map((agent, idx) => (
              <Card key={agent.id} className="bg-[#14243A] border-[#36C5F0]/25">
                <CardHeader className="mb-0">
                  <div className="mb-2 flex items-center justify-between gap-2">
                    <span className="font-mono text-xs font-bold text-[#E6B85C]">
                      AGENT 0{idx + 1}
                    </span>
                    <Badge variant="neutral" className="text-[10px]">
                      {agent.phase}
                    </Badge>
                  </div>
                  <CardTitle className="text-base text-[#F4F7FC]">{agent.name}</CardTitle>
                  <CardDescription className="text-xs text-[#A9B8CC]">
                    {agent.role}
                  </CardDescription>
                </CardHeader>
              </Card>
            ))}
          </div>
        </section>

        {/* B, C, D Command Panels */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <Card className="bg-[#14243A]">
            <h2 className="mb-3 flex items-center gap-2 font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
              <GitBranch className="h-5 w-5 text-[#36C5F0]" aria-hidden="true" />
              <span>{t.thor.intelligenceTitle}</span>
            </h2>
            <dl className="space-y-2.5 text-sm">
              <div className="flex justify-between rounded-lg bg-[#07111F]/65 px-3 py-2">
                <dt className="text-[#A9B8CC]">Identified complaints</dt>
                <dd className="font-mono font-bold text-[#36C5F0]">{complaints.length}</dd>
              </div>
              <div className="flex justify-between rounded-lg bg-[#07111F]/65 px-3 py-2">
                <dt className="text-[#A9B8CC]">Multi-issue reports</dt>
                <dd className="font-mono font-bold text-[#F4F7FC]">{multiIssueCount}</dd>
              </div>
              <div className="flex justify-between rounded-lg bg-[#07111F]/65 px-3 py-2">
                <dt className="text-[#A9B8CC]">Duplicate detection</dt>
                <dd className="text-xs text-[#E6B85C]">Pending Phase 4</dd>
              </div>
            </dl>
          </Card>

          <Card className="bg-[#14243A]">
            <h2 className="mb-3 flex items-center gap-2 font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
              <HeartPulse className="h-5 w-5 text-[#E6B85C]" aria-hidden="true" />
              <span>{t.thor.communityTitle}</span>
            </h2>
            <dl className="space-y-2.5 text-sm">
              <div className="flex justify-between rounded-lg bg-[#07111F]/65 px-3 py-2">
                <dt className="text-[#A9B8CC]">High / critical priority</dt>
                <dd className="font-mono font-bold text-[#E6B85C]">{highRiskCount}</dd>
              </div>
              <div className="flex justify-between rounded-lg bg-[#07111F]/65 px-3 py-2">
                <dt className="flex items-center gap-1 text-[#A9B8CC]">
                  <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
                  Clusters (PostGIS)
                </dt>
                <dd className="text-xs text-[#36C5F0]">Schema ready</dd>
              </div>
              <div className="flex justify-between rounded-lg bg-[#07111F]/65 px-3 py-2">
                <dt className="text-[#A9B8CC]">Environmental risk signals</dt>
                <dd className="text-xs text-[#E6B85C]">Human review only</dd>
              </div>
            </dl>
            <Link
              href="/thor/community-intelligence"
              className="mt-4 inline-flex items-center gap-1.5 text-xs font-semibold text-[#36C5F0] hover:underline"
            >
              <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
              Open Community Intelligence &amp; Geographic AI →
            </Link>
            <br />
            <Link
              href="/thor/model-lab"
              className="mt-2 inline-flex items-center gap-1.5 text-xs font-semibold text-[#E6B85C] hover:underline"
            >
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
              Open THOR Model Lab (Admin) →
            </Link>
            <br />
            <Link
              href="/admin/demo-control"
              className="mt-2 inline-flex items-center gap-1.5 text-xs font-semibold text-[#36C5F0] hover:underline"
            >
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              Open Demo Control (Admin) →
            </Link>
          </Card>

          <Card className="bg-[#14243A] thor-gold-border">
            <h2 className="mb-3 flex items-center gap-2 font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
              <Zap className="h-5 w-5 text-[#E6B85C]" aria-hidden="true" />
              <span>{t.thor.coordinationTitle}</span>
            </h2>
            <p className="mb-3 text-xs leading-relaxed text-[#A9B8CC]">
              {t.thor.approvalGateNote}
            </p>
            <ul className="space-y-1.5 text-xs text-[#F4F7FC]">
              <li>• Proposed AI actions: Pending Phase 4 agent service</li>
              <li>• Work-order approvals: Enforced by DB CHECK + officer role</li>
              <li>• Official government dispatch: Not integrated</li>
            </ul>
          </Card>
        </div>

        {/* GOVCONNECT 360 Government Integration Dashboard */}
        <GovConnectPanel />

        {/* Honest Integration Gap Table */}
        <Card className="bg-[#101D30]">
          <h2 className="mb-3 font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
            Pending Backend Contracts (Phase 4)
          </h2>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            {MISSING_BACKEND_ENDPOINTS.map((ep) => (
              <div
                key={ep.id}
                className="rounded-xl border border-[#36C5F0]/20 bg-[#07111F]/65 p-3 text-xs"
              >
                <p className="font-mono font-semibold text-[#36C5F0]">
                  {ep.method} {ep.path}
                </p>
                <p className="mt-1 text-[#A9B8CC]">{ep.purpose}</p>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}

export default function ThorCommandCenterPage() {
  return (
    <AppShell>
      <RoleGuard allowedRoles={["officer", "admin"]} workspaceName="THOR Intelligence Command Centre">
        <ThorCommandContent />
      </RoleGuard>
    </AppShell>
  );
}
