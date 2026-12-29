"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Search } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Card } from "@/components/ui/card";
import {
  ComplaintStatusBadge,
  EmptyState,
  ErrorState,
  LoadingState,
  PriorityBadge,
} from "@/components/ui/state-views";
import { ApiError } from "@/lib/api/api-client";
import { api } from "@/lib/api/endpoints";
import type { Complaint } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/auth-context";
import { useLocale } from "@/lib/i18n/locale-context";

export default function CitizenComplaintsPage() {
  const { t, locale } = useLocale();
  const { status: authStatus, accessToken } = useAuth();
  const [items, setItems] = useState<Complaint[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (authStatus !== "authenticated" || !accessToken) return;
    const controller = new AbortController();
    const id = window.setTimeout(() => {
      setLoading(true);
      setError(null);
      api
        .listComplaints(accessToken, 50, 0, controller.signal)
        .then((rows) => setItems(rows))
        .catch((err) => {
          if (controller.signal.aborted) return;
          if (err instanceof ApiError && err.kind === "not_configured") {
            setError(t.common.dbNotConfigured);
          } else {
            setError(err instanceof Error ? err.message : t.common.apiError);
          }
        })
        .finally(() => {
          if (!controller.signal.aborted) setLoading(false);
        });
    }, 0);
    return () => {
      window.clearTimeout(id);
      controller.abort();
    };
  }, [authStatus, accessToken, t.common.apiError, t.common.dbNotConfigured]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (item) =>
        item.reference_code.toLowerCase().includes(q) ||
        (item.description_en ?? "").toLowerCase().includes(q) ||
        (item.description_te ?? "").toLowerCase().includes(q),
    );
  }, [items, search]);

  return (
    <AppShell>
      <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h1 className="font-[family-name:var(--font-display)] text-3xl font-bold text-[#F4F7FC]">
              {t.citizen.complaintsPage.title}
            </h1>
            <p className="mt-1 text-sm text-[#A9B8CC]">{t.citizen.complaintsPage.subtitle}</p>
          </div>
          <div className="relative w-full sm:w-72">
            <Search className="pointer-events-none absolute top-3.5 left-3.5 h-4 w-4 text-[#A9B8CC]" aria-hidden="true" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={t.common.search}
              className="h-11 w-full rounded-xl border border-[#36C5F0]/35 bg-[#101D30] pr-4 pl-10 text-sm text-[#F4F7FC] focus-visible:border-[#36C5F0] focus-visible:outline-none"
            />
          </div>
        </div>

        {loading ? (
          <LoadingState />
        ) : error ? (
          <ErrorState message={error} />
        ) : authStatus !== "authenticated" || filtered.length === 0 ? (
          <EmptyState
            title={t.citizen.complaintsPage.emptyTitle}
            body={
              authStatus === "authenticated"
                ? t.citizen.complaintsPage.emptyBody
                : t.common.signInRequired
            }
            action={
              <Link
                href={authStatus === "authenticated" ? "/citizen/report" : "/login"}
                className="inline-flex h-11 items-center rounded-lg bg-[#E6B85C] px-5 text-sm font-semibold text-[#07111F]"
              >
                {authStatus === "authenticated" ? t.citizen.shortcuts.reportTitle : t.common.goToLogin}
              </Link>
            }
          />
        ) : (
          <div className="grid grid-cols-1 gap-4">
            {filtered.map((item) => (
              <Link key={item.id} href={`/citizen/complaints/${item.id}`}>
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
                  <p className="mt-3 text-sm text-[#F4F7FC]">
                    {(locale === "te" ? item.description_te : item.description_en) ||
                      item.description_en ||
                      item.description_te ||
                      item.original_transcript}
                  </p>
                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-[#A9B8CC]">
                    <span>{item.created_at ? new Date(item.created_at).toLocaleString() : "—"}</span>
                    <span className="font-semibold text-[#E6B85C]">
                      {t.citizen.complaintsPage.viewDetails} →
                    </span>
                  </div>
                </Card>
              </Link>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
