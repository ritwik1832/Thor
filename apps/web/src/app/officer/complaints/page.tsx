"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Search } from "lucide-react";
import { RoleGuard } from "@/components/auth/role-guard";
import { AppShell } from "@/components/layout/app-shell";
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

function OfficerComplaintsContent() {
  const { t } = useLocale();
  const { accessToken } = useAuth();
  const [items, setItems] = useState<Complaint[]>([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!accessToken) return;
    const controller = new AbortController();
    const id = window.setTimeout(() => {
      setLoading(true);
      setError(null);
      api
        .listComplaints(accessToken, 100, 0, controller.signal)
        .then((rows) => setItems(rows))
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

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return items.filter((c) => {
      const okStatus = statusFilter === "all" || c.status === statusFilter;
      const okQuery =
        !q ||
        c.reference_code.toLowerCase().includes(q) ||
        (c.description_en ?? "").toLowerCase().includes(q) ||
        (c.description_te ?? "").toLowerCase().includes(q);
      return okStatus && okQuery;
    });
  }, [items, search, statusFilter]);

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="font-[family-name:var(--font-display)] text-3xl font-bold text-[#F4F7FC]">
            Officer Complaint Queue
          </h1>
          <p className="mt-1 text-sm text-[#A9B8CC]">{t.officer.subtitle}</p>
        </div>
        <div className="flex gap-2">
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

      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState message={error} />
      ) : filtered.length === 0 ? (
        <EmptyState title={t.officer.emptyQueue} body={t.officer.subtitle} />
      ) : (
        <div className="space-y-3">
          {filtered.map((item) => (
            <Link key={item.id} href={`/officer/complaints/${item.id}`}>
              <Card className="bg-[#14243A] hover:border-[#36C5F0]/55">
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
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

export default function OfficerComplaintsPage() {
  return (
    <AppShell>
      <RoleGuard allowedRoles={["officer", "admin"]} workspaceName="Officer Complaints">
        <OfficerComplaintsContent />
      </RoleGuard>
    </AppShell>
  );
}
