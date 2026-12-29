"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { AlertTriangle, MapPin, Search } from "lucide-react";
import { RoleGuard } from "@/components/auth/role-guard";
import { DistributionChart } from "@/components/dashboard/distribution-chart";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  ComplaintStatusBadge,
  EmptyState,
  ErrorState,
  LoadingState,
  PriorityBadge,
} from "@/components/ui/state-views";
import { api } from "@/lib/api/endpoints";
import type { Complaint } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/auth-context";
import { useLocale } from "@/lib/i18n/locale-context";

const DEMO_SAMPLE_COMPLAINTS: Complaint[] = [
  {
    id: "demo-1",
    reference_code: "DEMO-2026-0001",
    citizen_id: "demo-citizen",
    description_en: "DEMO: Overflowing drain near bus stand",
    original_language: "en",
    structured_categories: ["drainage", "stagnant-water"],
    latitude: 17.375,
    longitude: 78.425,
    area_classification: "urban",
    primary_department_id: "Dept 10 (MA&UD)",
    source_channel: "web",
    priority: "high",
    status: "submitted",
    created_at: "2026-12-20T09:00:00Z",
    issues: [],
  },
  {
    id: "demo-2",
    reference_code: "DEMO-2026-0002",
    citizen_id: "demo-citizen",
    description_en: "DEMO: Village drinking water pipeline leak",
    original_language: "en",
    structured_categories: ["drinking-water"],
    latitude: 17.24,
    longitude: 78.59,
    area_classification: "rural",
    primary_department_id: "Dept 12 (PR&RD)",
    source_channel: "web",
    priority: "critical",
    status: "in_progress",
    created_at: "2026-12-28T09:00:00Z",
    issues: [],
  },
  {
    id: "demo-3",
    reference_code: "DEMO-2026-0003",
    citizen_id: "demo-citizen",
    description_en: "DEMO: Stagnant water health inspection request",
    original_language: "en",
    structured_categories: ["public-health-inspection"],
    latitude: 17.31,
    longitude: 78.51,
    area_classification: "rural",
    primary_department_id: "Dept 25 (HM&FW)",
    source_channel: "web",
    priority: "high",
    status: "resolved",
    created_at: "2026-12-25T09:00:00Z",
    issues: [],
  },
];

function OfficerDashboardContent() {
  const { t } = useLocale();
  const { accessToken } = useAuth();
  const [liveItems, setLiveItems] = useState<Complaint[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showDemo, setShowDemo] = useState(false);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");

  useEffect(() => {
    if (!accessToken) return;
    const controller = new AbortController();
    const id = window.setTimeout(() => {
      setLoading(true);
      setError(null);
      api
        .listComplaints(accessToken, 100, 0, controller.signal)
        .then((rows) => setLiveItems(rows))
        .catch((err) => {
          if (controller.signal.aborted) return;
          setError(err instanceof Error ? err.message : t.common.apiError);
        })
        .finally(() => {
          if (!controller.signal.aborted) setLoading(false);
        });
    }, 0);
    return () => {
      window.clearTimeout(id);
      controller.abort();
    };
  }, [accessToken, t.common.apiError]);

  const dataset = showDemo ? DEMO_SAMPLE_COMPLAINTS : liveItems;

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return dataset.filter((item) => {
      const matchStatus = statusFilter === "all" || item.status === statusFilter;
      const matchQuery =
        !q ||
        item.reference_code.toLowerCase().includes(q) ||
        (item.description_en ?? "").toLowerCase().includes(q);
      return matchStatus && matchQuery;
    });
  }, [dataset, search, statusFilter]);

  const metrics = useMemo(() => {
    const nowMs = new Date("2026-12-29T19:00:00Z").getTime();
    const pending = dataset.filter((c) =>
      ["submitted", "triaged", "assigned", "awaiting_approval"].includes(c.status),
    ).length;
    const inProgress = dataset.filter((c) => c.status === "in_progress").length;
    const completed = dataset.filter((c) => ["resolved", "closed"].includes(c.status)).length;
    const overdue = dataset.filter((c) => {
      if (["resolved", "closed", "rejected"].includes(c.status) || !c.created_at) return false;
      return nowMs - new Date(c.created_at).getTime() > 7 * 86_400_000;
    }).length;
    return { total: dataset.length, pending, inProgress, completed, overdue };
  }, [dataset]);

  const deptBars = useMemo(() => {
    const counts = new Map<string, number>();
    for (const c of dataset) {
      const key = c.primary_department_id || "Unassigned";
      counts.set(key, (counts.get(key) ?? 0) + 1);
    }
    return [...counts.entries()].map(([label, count]) => ({ label, count, tone: "gold" as const }));
  }, [dataset]);

  const categoryBars = useMemo(() => {
    const counts = new Map<string, number>();
    for (const c of dataset) {
      for (const cat of c.structured_categories) {
        counts.set(cat, (counts.get(cat) ?? 0) + 1);
      }
    }
    return [...counts.entries()].map(([label, count]) => ({ label, count, tone: "cyan" as const }));
  }, [dataset]);

  const geoPoints = dataset.filter((c) => c.latitude !== null && c.longitude !== null);

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <Badge variant="gold" className="mb-2">
            {t.officer.eyebrow}
          </Badge>
          <h1 className="font-[family-name:var(--font-display)] text-3xl font-bold text-[#F4F7FC]">
            {t.officer.title}
          </h1>
          <p className="mt-1 text-sm text-[#A9B8CC]">{t.officer.subtitle}</p>
        </div>
        <Button
          type="button"
          variant={showDemo ? "outline" : "gold"}
          size="sm"
          onClick={() => setShowDemo((prev) => !prev)}
        >
          {showDemo ? t.officer.exitDemo : t.officer.demoToggle}
        </Button>
      </div>

      {showDemo && (
        <div role="alert" className="flex items-center gap-2.5 rounded-xl border border-[#E6B85C] bg-[#E6B85C]/15 px-4 py-3 text-sm font-semibold text-[#E6B85C]">
          <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{t.common.demoLabel}</span>
        </div>
      )}

      {/* Metrics Strip */}
      <dl className="grid grid-cols-2 gap-4 md:grid-cols-5">
        {[
          { label: t.officer.metrics.total, value: metrics.total, color: "text-[#F4F7FC]" },
          { label: t.officer.metrics.pending, value: metrics.pending, color: "text-[#36C5F0]" },
          { label: t.officer.metrics.inProgress, value: metrics.inProgress, color: "text-[#E6B85C]" },
          { label: t.officer.metrics.completed, value: metrics.completed, color: "text-emerald-300" },
          { label: t.officer.metrics.overdue, value: metrics.overdue, color: "text-rose-300" },
        ].map((m) => (
          <Card key={m.label} className="p-4 text-center">
            <dt className="text-xs font-semibold tracking-wider text-[#A9B8CC] uppercase">
              {m.label}
            </dt>
            <dd className={`mt-1.5 font-[family-name:var(--font-display)] text-3xl font-bold ${m.color}`}>
              {m.value}
            </dd>
          </Card>
        ))}
      </dl>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <DistributionChart title={t.officer.deptChartTitle} bars={deptBars} />
        <DistributionChart title={t.officer.categoryChartTitle} bars={categoryBars} />
        <Card className="bg-[#14243A]">
          <h2 className="mb-2 font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
            {t.officer.geoTitle}
          </h2>
          <p className="mb-3 text-xs text-[#A9B8CC]">{t.officer.geoNote}</p>
          {geoPoints.length === 0 ? (
            <p className="text-sm text-[#A9B8CC]">No geolocated complaints yet.</p>
          ) : (
            <ul className="space-y-2 text-xs">
              {geoPoints.map((pt) => (
                <li
                  key={pt.id}
                  className="flex items-center justify-between rounded-lg border border-[#36C5F0]/20 bg-[#07111F]/65 px-3 py-2"
                >
                  <span className="flex items-center gap-1.5 font-mono text-[#36C5F0]">
                    <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
                    {pt.latitude?.toFixed(4)}, {pt.longitude?.toFixed(4)}
                  </span>
                  <span className="uppercase text-[#A9B8CC]">{pt.area_classification}</span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      {/* Filters & Activity */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <h2 className="font-[family-name:var(--font-display)] text-xl font-bold text-[#F4F7FC]">
          {t.officer.activityTitle}
        </h2>
        <div className="flex flex-col gap-2 sm:flex-row">
          <div className="relative">
            <Search className="pointer-events-none absolute top-3 left-3 h-4 w-4 text-[#A9B8CC]" aria-hidden="true" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={t.common.search}
              className="h-10 rounded-lg border border-[#36C5F0]/35 bg-[#101D30] pr-3 pl-9 text-sm text-[#F4F7FC]"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            aria-label="Filter by status"
            className="h-10 rounded-lg border border-[#36C5F0]/35 bg-[#101D30] px-3 text-sm text-[#F4F7FC]"
          >
            <option value="all">{t.common.all}</option>
            <option value="submitted">{t.statuses.submitted}</option>
            <option value="in_progress">{t.statuses.in_progress}</option>
            <option value="awaiting_approval">{t.statuses.awaiting_approval}</option>
            <option value="resolved">{t.statuses.resolved}</option>
          </select>
        </div>
      </div>

      {loading && !showDemo ? (
        <LoadingState />
      ) : error && !showDemo ? (
        <ErrorState message={error} />
      ) : filtered.length === 0 ? (
        <EmptyState title={t.officer.emptyQueue} body={t.officer.subtitle} />
      ) : (
        <div className="space-y-3">
          {filtered.map((item) => (
            <Link
              key={item.id}
              href={showDemo ? "/officer/complaints" : `/officer/complaints/${item.id}`}
              className="block rounded-xl border border-[#36C5F0]/20 bg-[#14243A] p-4 transition-colors hover:border-[#36C5F0]/55"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono text-sm font-bold text-[#36C5F0]">
                  {item.reference_code}
                </span>
                <div className="flex items-center gap-2">
                  <PriorityBadge priority={item.priority} />
                  <ComplaintStatusBadge status={item.status} />
                </div>
              </div>
              <p className="mt-2 text-sm text-[#F4F7FC]">
                {item.description_en || item.description_te || item.original_transcript}
              </p>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

export default function OfficerDashboardPage() {
  return (
    <AppShell>
      <RoleGuard allowedRoles={["officer", "admin"]} workspaceName="Officer Dashboard">
        <OfficerDashboardContent />
      </RoleGuard>
    </AppShell>
  );
}
