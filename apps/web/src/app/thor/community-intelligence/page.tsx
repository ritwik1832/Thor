"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowLeft,
  Building2,
  Copy,
  HeartPulse,
  Layers,
  Map as MapIcon,
  RefreshCw,
  ShieldCheck,
  TrendingUp,
} from "lucide-react";
import { RoleGuard } from "@/components/auth/role-guard";
import { AppShell } from "@/components/layout/app-shell";
import { TrendChart } from "@/components/community/trend-chart";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  communityApi,
  type CommunityInsight,
  type CommunityOverview,
  type ComplaintCluster,
  type DatasetMode,
  type DepartmentAnalyticsItem,
  type DuplicateLinkRecord,
  type HeatmapResponse,
  type TrendComparison,
} from "@/lib/api/community";
import { useAuth } from "@/lib/auth/auth-context";

const CommunityMap = dynamic(
  () => import("@/components/community/community-map").then((m) => m.CommunityMap),
  {
    ssr: false,
    loading: () => (
      <div className="flex h-[360px] items-center justify-center rounded-2xl border border-[#36C5F0]/25 bg-[#07111F] text-sm text-[#A9B8CC]">
        Loading interactive geographic map…
      </div>
    ),
  },
);

const CATEGORY_OPTIONS = [
  "",
  "drainage",
  "garbage",
  "sewage",
  "drinking_water",
  "road_damage",
  "streetlight",
  "stagnant_water",
  "sanitation",
  "public_health",
];

function CommunityIntelligenceContent() {
  const { accessToken } = useAuth();
  const [dataset, setDataset] = useState<DatasetMode>("demo");
  const [windowDays, setWindowDays] = useState<number>(30);
  const [category, setCategory] = useState<string>("");
  const [locality, setLocality] = useState<string>("");
  const [selectedCluster, setSelectedCluster] = useState<ComplaintCluster | null>(null);

  const [overview, setOverview] = useState<CommunityOverview | null>(null);
  const [heatmap, setHeatmap] = useState<HeatmapResponse | null>(null);
  const [clusters, setClusters] = useState<ComplaintCluster[]>([]);
  const [trends, setTrends] = useState<TrendComparison | null>(null);
  const [duplicates, setDuplicates] = useState<DuplicateLinkRecord[]>([]);
  const [insights, setInsights] = useState<CommunityInsight[]>([]);
  const [departments, setDepartments] = useState<DepartmentAnalyticsItem[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [refreshTick, setRefreshTick] = useState<number>(0);

  const loadAll = useCallback(() => {
    setLoading(true);
    setError(null);
    setRefreshTick((t) => t + 1);
  }, []);

  useEffect(() => {
    if (!accessToken) return;
    const controller = new AbortController();
    const { signal } = controller;

    const opts = {
      dataset,
      windowDays,
      category: category || undefined,
      locality: locality.trim() || undefined,
    };

    Promise.all([
      communityApi.overview(accessToken, opts, signal),
      communityApi.heatmap(accessToken, opts, signal),
      communityApi.clusters(accessToken, opts, signal),
      communityApi.trends(
        accessToken,
        { ...opts, windowDays: Math.min(windowDays, 30) },
        signal,
      ),
      communityApi.duplicates(accessToken, opts, signal),
      communityApi.insights(accessToken, opts, signal),
      communityApi.departments(accessToken, { dataset, windowDays }, signal),
    ])
      .then(([ov, hm, cl, tr, dp, ins, dep]) => {
        if (signal.aborted) return;
        setOverview(ov);
        setHeatmap(hm);
        setClusters(cl);
        setTrends(tr);
        setDuplicates(dp);
        setInsights(ins);
        setDepartments(dep);
        setError(null);
      })
      .catch((err) => {
        if (signal.aborted) return;
        setError(err instanceof Error ? err.message : "Failed to load community intelligence.");
      })
      .finally(() => {
        if (!signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [accessToken, dataset, windowDays, category, locality, refreshTick]);

  async function handleReview(
    clusterId: string,
    reviewStatus: "confirmed" | "dismissed" | "escalated",
  ) {
    if (!accessToken) return;
    try {
      const updated = await communityApi.reviewCluster(accessToken, clusterId, dataset, {
        review_status: reviewStatus,
        notes: `Reviewed via Community Intelligence dashboard (${reviewStatus}).`,
      });
      setClusters((prev) => prev.map((c) => (c.cluster_id === clusterId ? updated : c)));
      if (selectedCluster?.cluster_id === clusterId) setSelectedCluster(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Review submission failed.");
    }
  }

  return (
    <div className="relative overflow-hidden">
      <div aria-hidden="true" className="storm-grid pointer-events-none absolute inset-0 opacity-40" />
      <div className="relative mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
        {/* Header */}
        <section className="thor-glass thor-gold-border rounded-3xl p-6 sm:p-8">
          <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
            <div className="space-y-2">
              <Link
                href="/thor/command-center"
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#36C5F0] hover:underline"
              >
                <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
                Back to THOR Command Centre
              </Link>
              <h1 className="font-[family-name:var(--font-display)] text-3xl font-bold tracking-tight text-[#F4F7FC] sm:text-4xl">
                Community Intelligence &amp; Geographic AI
              </h1>
              <p className="max-w-3xl text-sm text-[#A9B8CC]">
                Privacy-aggregated PostGIS clustering, multi-factor duplicate intelligence, and
                equivalent-period trend analysis. Exact citizen coordinates are never displayed on
                general maps.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <div
                role="group"
                aria-label="Dataset separation selector"
                className="inline-flex rounded-xl border border-[#E6B85C]/40 bg-[#07111F] p-1"
              >
                <button
                  type="button"
                  onClick={() => setDataset("demo")}
                  className={`rounded-lg px-3 py-1.5 text-xs font-bold cursor-pointer ${
                    dataset === "demo"
                      ? "bg-[#E6B85C] text-[#07111F]"
                      : "text-[#A9B8CC] hover:text-[#F4F7FC]"
                  }`}
                >
                  DEMO DATA
                </button>
                <button
                  type="button"
                  onClick={() => setDataset("live")}
                  className={`rounded-lg px-3 py-1.5 text-xs font-bold cursor-pointer ${
                    dataset === "live"
                      ? "bg-[#36C5F0] text-[#07111F]"
                      : "text-[#A9B8CC] hover:text-[#F4F7FC]"
                  }`}
                >
                  LIVE DATA
                </button>
              </div>
              <Button variant="outline" size="sm" onClick={() => void loadAll()}>
                <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
                Refresh
              </Button>
            </div>
          </div>

          {dataset === "demo" && (
            <div className="mt-4 flex items-center gap-2 rounded-xl border border-[#E6B85C]/50 bg-[#E6B85C]/10 px-4 py-2.5 text-xs font-semibold text-[#E6B85C]">
              <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>
                DEMO DATA ACTIVE — Fictional synthetic Andhra Pradesh demonstration complaints
                (is_simulated=true). Never mixed with live government statistics.
              </span>
            </div>
          )}

          {error && (
            <div className="mt-4 rounded-xl border border-red-400/40 bg-red-500/10 px-4 py-2.5 text-xs text-red-200">
              {error}
            </div>
          )}
        </section>

        {/* Filters */}
        <Card className="bg-[#101D30]">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 lg:grid-cols-4">
            <label className="space-y-1 text-xs">
              <span className="font-semibold text-[#A9B8CC]">Category Filter</span>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full rounded-lg border border-[#36C5F0]/30 bg-[#07111F] px-3 py-2 text-sm text-[#F4F7FC]"
              >
                {CATEGORY_OPTIONS.map((c) => (
                  <option key={c || "all"} value={c}>
                    {c ? c.replaceAll("_", " ") : "All categories"}
                  </option>
                ))}
              </select>
            </label>
            <label className="space-y-1 text-xs">
              <span className="font-semibold text-[#A9B8CC]">Reporting Period</span>
              <select
                value={windowDays}
                onChange={(e) => setWindowDays(Number(e.target.value))}
                className="w-full rounded-lg border border-[#36C5F0]/30 bg-[#07111F] px-3 py-2 text-sm text-[#F4F7FC]"
              >
                <option value={1}>Last 24 hours</option>
                <option value={7}>Last 7 days</option>
                <option value={30}>Last 30 days</option>
                <option value={90}>Last 90 days</option>
              </select>
            </label>
            <label className="space-y-1 text-xs">
              <span className="font-semibold text-[#A9B8CC]">Locality Filter</span>
              <input
                type="text"
                value={locality}
                onChange={(e) => setLocality(e.target.value)}
                placeholder="e.g. Demo Sector Alpha"
                className="w-full rounded-lg border border-[#36C5F0]/30 bg-[#07111F] px-3 py-2 text-sm text-[#F4F7FC] placeholder:text-[#A9B8CC]/50"
              />
            </label>
            <div className="flex flex-col justify-end text-xs text-[#A9B8CC]">
              <span className="inline-flex items-center gap-1.5 text-[#36C5F0]">
                <ShieldCheck className="h-4 w-4" aria-hidden="true" />
                Privacy min: {overview?.privacy_min_reports ?? 5} distinct reports
              </span>
              <span className="font-mono text-[11px]">
                CRS: {overview?.projected_crs ?? "EPSG:32644"} (metric)
              </span>
            </div>
          </div>
        </Card>

        {/* A. Top KPIs */}
        <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {[
            {
              label: "Total Reports",
              value: overview?.total_reports ?? 0,
              sub: `${overview?.missing_location_reports ?? 0} without GPS`,
              icon: Activity,
              accent: "text-[#36C5F0]",
            },
            {
              label: "Potential Duplicates",
              value: overview?.potential_duplicate_links ?? 0,
              sub: "Never auto-merged",
              icon: Copy,
              accent: "text-[#E6B85C]",
            },
            {
              label: "Geographic Clusters",
              value: overview?.visible_clusters ?? 0,
              sub: `${overview?.suppressed_clusters ?? 0} privacy-suppressed`,
              icon: Layers,
              accent: "text-[#36C5F0]",
            },
            {
              label: "Recurring Problems",
              value: overview?.recurring_problems ?? 0,
              sub: "Equal-period comparison",
              icon: TrendingUp,
              accent: "text-[#E6B85C]",
            },
            {
              label: "Env. Risk Signals",
              value: overview?.environmental_risk_signals ?? 0,
              sub: "Human review required",
              icon: HeartPulse,
              accent: "text-rose-400",
            },
          ].map((kpi) => {
            const Icon = kpi.icon;
            return (
              <Card key={kpi.label} className="bg-[#14243A]">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-[#A9B8CC]">{kpi.label}</span>
                  <Icon className={`h-4 w-4 ${kpi.accent}`} aria-hidden="true" />
                </div>
                <p className={`mt-2 font-mono text-3xl font-bold ${kpi.accent}`}>{kpi.value}</p>
                <p className="mt-1 text-[11px] text-[#A9B8CC]">{kpi.sub}</p>
              </Card>
            );
          })}
        </section>

        {/* B. Geographical Heatmap */}
        <Card className="bg-[#14243A] space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="flex items-center gap-2 font-[family-name:var(--font-display)] text-xl font-bold text-[#F4F7FC]">
                <MapIcon className="h-5 w-5 text-[#36C5F0]" aria-hidden="true" />
                Aggregated Geographic Heatmap
              </h2>
              <p className="text-xs text-[#A9B8CC]">
                {heatmap?.caveat ??
                  "Cells below the privacy threshold are suppressed automatically."}
              </p>
            </div>
            {heatmap && (
              <Badge variant="neutral">
                Suppressed: {heatmap.suppressed_cell_count} cell(s) /{" "}
                {heatmap.suppressed_report_count} report(s)
              </Badge>
            )}
          </div>
          <CommunityMap
            cells={heatmap?.cells ?? []}
            clusters={clusters}
            isSimulated={dataset === "demo"}
            onSelectCluster={setSelectedCluster}
          />
        </Card>

        {/* C. Cluster Explorer & D. Community Insights */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Card className="bg-[#14243A] space-y-4">
            <h2 className="font-[family-name:var(--font-display)] text-xl font-bold text-[#F4F7FC]">
              Cluster Explorer
            </h2>
            {clusters.length === 0 ? (
              <p className="text-sm text-[#A9B8CC]">
                {dataset === "live"
                  ? "No live clusters available yet. Remote Supabase migrations must be applied before live analytics populate."
                  : "No visible clusters match the current filters."}
              </p>
            ) : (
              <div className="space-y-3">
                {clusters.map((cl) => (
                  <div
                    key={cl.cluster_id}
                    className={`rounded-xl border p-4 text-xs transition-colors ${
                      selectedCluster?.cluster_id === cl.cluster_id
                        ? "border-[#E6B85C] bg-[#07111F]"
                        : "border-[#36C5F0]/25 bg-[#07111F]/65"
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-mono font-bold text-[#36C5F0]">{cl.cluster_id}</span>
                      <div className="flex items-center gap-1.5">
                        {cl.has_health_risk_signal && (
                          <Badge variant="gold" className="text-[10px]">
                            Health signal
                          </Badge>
                        )}
                        <Badge variant="neutral" className="text-[10px]">
                          {cl.review_status}
                        </Badge>
                      </div>
                    </div>
                    <p className="mt-1.5 font-semibold text-[#F4F7FC]">
                      {cl.locality_label} — {cl.category.replaceAll("_", " ")}
                    </p>
                    <p className="mt-1 text-[#A9B8CC]">
                      Reports: <strong className="text-[#F4F7FC]">{cl.complaint_count}</strong> ·
                      Radius: ~{Math.round(cl.extent_radius_meters)}m · Confidence:{" "}
                      {Math.round(cl.confidence * 100)}% · CRS: {cl.projected_crs}
                    </p>
                    <div className="mt-3 flex flex-wrap gap-2">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => void handleReview(cl.cluster_id, "confirmed")}
                      >
                        Confirm
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => void handleReview(cl.cluster_id, "escalated")}
                      >
                        Escalate
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => void handleReview(cl.cluster_id, "dismissed")}
                      >
                        Dismiss
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card className="bg-[#14243A] space-y-4">
            <h2 className="font-[family-name:var(--font-display)] text-xl font-bold text-[#F4F7FC]">
              Evidence-Backed Community Insights
            </h2>
            {insights.length === 0 ? (
              <p className="text-sm text-[#A9B8CC]">
                No community insights generated for the selected dataset and filters.
              </p>
            ) : (
              <div className="space-y-3">
                {insights.map((ins) => (
                  <div
                    key={ins.insight_id}
                    className="rounded-xl border border-[#36C5F0]/25 bg-[#07111F]/65 p-4 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <Badge variant={ins.is_health_signal ? "gold" : "neutral"}>
                        {ins.insight_type.replaceAll("_", " ")}
                      </Badge>
                      <span className="font-mono text-[#A9B8CC]">
                        Confidence: {Math.round(ins.confidence * 100)}%
                      </span>
                    </div>
                    <p className="mt-2 font-semibold text-[#F4F7FC]">{ins.title_en}</p>
                    <p className="mt-1 leading-relaxed text-[#A9B8CC]">{ins.explanation_en}</p>
                    <ul className="mt-2 space-y-0.5 text-[11px] text-[#36C5F0]">
                      {ins.supporting_evidence.map((ev) => (
                        <li key={ev}>• {ev}</li>
                      ))}
                    </ul>
                    <p className="mt-2 text-[11px] italic text-[#E6B85C]/90">
                      {ins.uncertainty_note}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>

        {/* E. Trend Analysis */}
        <Card className="bg-[#14243A] space-y-4">
          <h2 className="flex items-center gap-2 font-[family-name:var(--font-display)] text-xl font-bold text-[#F4F7FC]">
            <TrendingUp className="h-5 w-5 text-[#E6B85C]" aria-hidden="true" />
            Temporal Trend Analysis
          </h2>
          {trends ? (
            <TrendChart trends={trends} />
          ) : (
            <p className="text-sm text-[#A9B8CC]">No trend data loaded yet.</p>
          )}
        </Card>

        {/* F. Department Intelligence & Duplicate Candidates */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Card className="bg-[#14243A] space-y-4">
            <CardHeader className="mb-0">
              <CardTitle className="flex items-center gap-2 text-xl text-[#F4F7FC]">
                <Building2 className="h-5 w-5 text-[#36C5F0]" aria-hidden="true" />
                Department Intelligence
              </CardTitle>
              <CardDescription className="text-xs text-[#E6B85C]">
                All priority levels below are AI recommendations requiring officer review.
              </CardDescription>
            </CardHeader>
            <div className="space-y-3">
              {departments.length === 0 ? (
                <p className="text-sm text-[#A9B8CC]">No department metrics in this dataset.</p>
              ) : (
                departments.map((d) => (
                  <div
                    key={d.department_code}
                    className="rounded-xl border border-[#36C5F0]/25 bg-[#07111F]/65 p-4 text-xs"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-[#F4F7FC]">
                        Dept {d.department_code}: {d.department_name}
                      </span>
                      <Badge variant="gold" className="text-[10px]">
                        Rec: {d.recommended_priority}
                      </Badge>
                    </div>
                    <p className="mt-1.5 text-[#A9B8CC]">
                      Reports: {d.total_reports} · Unresolved: {d.unresolved_reports} · Hotspots:{" "}
                      {d.hotspot_count} · Env signals: {d.health_signal_count}
                    </p>
                  </div>
                ))
              )}
            </div>
          </Card>

          <Card className="bg-[#14243A] space-y-4">
            <h2 className="font-[family-name:var(--font-display)] text-xl font-bold text-[#F4F7FC]">
              Potential Duplicate &amp; Related Reports
            </h2>
            <p className="text-xs text-[#A9B8CC]">
              Originals are always preserved; no complaints are automatically merged or deleted.
            </p>
            <div className="space-y-2.5 max-h-80 overflow-y-auto pr-1">
              {duplicates.length === 0 ? (
                <p className="text-sm text-[#A9B8CC]">No duplicate candidates detected.</p>
              ) : (
                duplicates.slice(0, 10).map((lk) => (
                  <div
                    key={`${lk.source_complaint_id}-${lk.target_complaint_id}`}
                    className="rounded-xl border border-[#36C5F0]/20 bg-[#07111F]/65 p-3 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-mono text-[#36C5F0]">
                        {lk.source_reference} ↔ {lk.target_reference}
                      </span>
                      <Badge variant="neutral" className="text-[10px]">
                        {lk.relationship_type.replaceAll("_", " ")} ·{" "}
                        {Math.round(lk.similarity_score * 100)}%
                      </Badge>
                    </div>
                    <p className="mt-1 text-[#A9B8CC]">{lk.reason}</p>
                  </div>
                ))
              )}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}

export default function CommunityIntelligencePage() {
  return (
    <AppShell>
      <RoleGuard
        allowedRoles={["officer", "admin"]}
        workspaceName="THOR Community Intelligence & Geographic AI"
      >
        <CommunityIntelligenceContent />
      </RoleGuard>
    </AppShell>
  );
}
