"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, Clock, Info } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import {
  ComplaintStatusBadge,
  EmptyState,
  ErrorState,
  LoadingState,
  PriorityBadge,
} from "@/components/ui/state-views";
import { api } from "@/lib/api/endpoints";
import type { Complaint, ComplaintStatusResponse } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/auth-context";
import { useLocale } from "@/lib/i18n/locale-context";

export default function CitizenComplaintDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { t, locale } = useLocale();
  const { status: authStatus, accessToken } = useAuth();
  const [complaint, setComplaint] = useState<Complaint | null>(null);
  const [statusData, setStatusData] = useState<ComplaintStatusResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (authStatus !== "authenticated" || !accessToken || !id) return;
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      setLoading(true);
      setError(null);
      Promise.all([
        api.getComplaint(accessToken, id, controller.signal),
        api.getComplaintStatus(accessToken, id, controller.signal),
      ])
        .then(([detail, st]) => {
          setComplaint(detail);
          setStatusData(st);
        })
        .catch((err) => {
          if (controller.signal.aborted) return;
          setError(err instanceof Error ? err.message : t.common.apiError);
        })
        .finally(() => {
          if (!controller.signal.aborted) setLoading(false);
        });
    }, 0);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [authStatus, accessToken, id, t.common.apiError]);

  return (
    <AppShell>
      <div className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
        <Link
          href="/citizen/complaints"
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#36C5F0] hover:underline"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          <span>{t.common.back}</span>
        </Link>

        {authStatus !== "authenticated" ? (
          <EmptyState
            title={t.common.signInRequired}
            body={t.citizen.complaintsPage.emptyBody}
            action={
              <Link href="/login" className="inline-flex h-11 items-center rounded-lg bg-[#E6B85C] px-5 text-sm font-semibold text-[#07111F]">
                {t.common.goToLogin}
              </Link>
            }
          />
        ) : loading ? (
          <LoadingState />
        ) : error ? (
          <ErrorState message={error} />
        ) : !complaint ? (
          <EmptyState title={t.common.notAvailable} body="Complaint not found or access denied." />
        ) : (
          <div className="space-y-6">
            <Card className="thor-glass thor-gold-border">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-[#A9B8CC]">
                    {t.citizen.detailPage.reference}
                  </p>
                  <h1 className="font-mono text-2xl font-bold text-[#36C5F0]">
                    {complaint.reference_code}
                  </h1>
                </div>
                <div className="flex items-center gap-2">
                  <PriorityBadge priority={complaint.priority} />
                  <ComplaintStatusBadge status={complaint.status} />
                </div>
              </div>
              <p className="mt-4 text-base leading-relaxed text-[#F4F7FC]">
                {(locale === "te" ? complaint.description_te : complaint.description_en) ||
                  complaint.description_en ||
                  complaint.description_te ||
                  complaint.original_transcript}
              </p>
              <dl className="mt-5 grid grid-cols-1 gap-4 border-t border-[#36C5F0]/15 pt-4 text-sm sm:grid-cols-2">
                <div>
                  <dt className="text-xs text-[#A9B8CC]">{t.citizen.detailPage.submittedOn}</dt>
                  <dd className="mt-0.5 font-medium text-[#F4F7FC]">
                    {complaint.created_at ? new Date(complaint.created_at).toLocaleString() : "—"}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-[#A9B8CC]">{t.citizen.detailPage.department}</dt>
                  <dd className="mt-0.5 font-medium text-[#F4F7FC]">
                    {complaint.primary_department_id || t.citizen.detailPage.unassignedDept}
                  </dd>
                </div>
              </dl>
            </Card>

            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
              <Card>
                <h2 className="mb-4 font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
                  {t.citizen.detailPage.issuesTitle}
                </h2>
                {complaint.issues.length === 0 ? (
                  <p className="text-sm text-[#A9B8CC]">No structured sub-issues recorded yet.</p>
                ) : (
                  <ul className="space-y-3">
                    {complaint.issues.map((issue) => (
                      <li key={issue.id} className="rounded-xl border border-[#36C5F0]/20 bg-[#07111F]/60 p-3.5">
                        <div className="flex items-center justify-between gap-2">
                          <Badge variant="electric">{issue.category_label}</Badge>
                          <PriorityBadge priority={issue.severity} />
                        </div>
                        <p className="mt-2 text-sm text-[#F4F7FC]">
                          {(locale === "te" ? issue.summary_te : issue.summary_en) ||
                            issue.summary_en ||
                            issue.summary_te}
                        </p>
                      </li>
                    ))}
                  </ul>
                )}
              </Card>

              <Card>
                <h2 className="mb-4 font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
                  {t.citizen.detailPage.timelineTitle}
                </h2>
                {!statusData || statusData.history.length === 0 ? (
                  <p className="text-sm text-[#A9B8CC]">No timeline events yet.</p>
                ) : (
                  <ol className="space-y-3">
                    {statusData.history.map((evt) => (
                      <li key={evt.id} className="flex items-start gap-3 rounded-xl border border-[#36C5F0]/15 bg-[#07111F]/60 p-3.5">
                        <Clock className="mt-0.5 h-4 w-4 shrink-0 text-[#E6B85C]" aria-hidden="true" />
                        <div className="text-sm">
                          <p className="font-semibold text-[#F4F7FC]">
                            {(locale === "te" ? evt.message_te : evt.message_en) || evt.event_type}
                          </p>
                          <p className="mt-0.5 text-xs text-[#A9B8CC]">
                            {evt.created_at ? new Date(evt.created_at).toLocaleString() : "—"}
                          </p>
                        </div>
                      </li>
                    ))}
                  </ol>
                )}
              </Card>
            </div>

            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
              <Card>
                <h2 className="mb-2 font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
                  {t.citizen.detailPage.evidenceTitle}
                </h2>
                <p className="flex items-start gap-2 text-xs text-[#A9B8CC]">
                  <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#E6B85C]" aria-hidden="true" />
                  <span>{t.citizen.detailPage.evidencePending}</span>
                </p>
              </Card>
              <Card>
                <h2 className="mb-2 font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
                  {t.citizen.detailPage.feedbackTitle}
                </h2>
                <p className="flex items-start gap-2 text-xs text-[#A9B8CC]">
                  <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#36C5F0]" aria-hidden="true" />
                  <span>{t.citizen.detailPage.feedbackNote}</span>
                </p>
              </Card>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
