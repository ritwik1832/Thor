"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, Info, ShieldCheck } from "lucide-react";
import { RoleGuard } from "@/components/auth/role-guard";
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
import type { Complaint, ComplaintStatusResponse } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/auth-context";
import { useLocale } from "@/lib/i18n/locale-context";

function OfficerComplaintDetailContent() {
  const { id } = useParams<{ id: string }>();
  const { t } = useLocale();
  const { accessToken } = useAuth();
  const [complaint, setComplaint] = useState<Complaint | null>(null);
  const [statusData, setStatusData] = useState<ComplaintStatusResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [actionNotice, setActionNotice] = useState<string | null>(null);

  useEffect(() => {
    if (!accessToken || !id) return;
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
  }, [accessToken, id, t.common.apiError]);

  function handleMissingMutation(actionName: string) {
    setActionNotice(
      `"${actionName}" requires the Phase 4 backend authorization & audit mutation endpoint (/api/v1/work-orders/{id}/decision or /api/v1/complaints/{id}/assign). No change was saved.`,
    );
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
      <Link
        href="/officer/complaints"
        className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#36C5F0] hover:underline"
      >
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        <span>{t.common.back}</span>
      </Link>

      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState message={error} />
      ) : !complaint ? (
        <EmptyState title={t.common.notAvailable} body="Complaint not found or unauthorized." />
      ) : (
        <div className="space-y-6">
          <Card className="thor-glass thor-gold-border">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h1 className="font-mono text-2xl font-bold text-[#36C5F0]">
                {complaint.reference_code}
              </h1>
              <div className="flex items-center gap-2">
                <PriorityBadge priority={complaint.priority} />
                <ComplaintStatusBadge status={complaint.status} />
              </div>
            </div>
            <p className="mt-4 text-base text-[#F4F7FC]">
              {complaint.description_en || complaint.description_te || complaint.original_transcript}
            </p>
            <div className="mt-4 flex flex-wrap gap-2">
              {complaint.structured_categories.map((cat) => (
                <Badge key={cat} variant="neutral">
                  {cat}
                </Badge>
              ))}
            </div>
          </Card>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <Card>
              <h2 className="mb-3 font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
                AI Recommendations & Similar Complaints
              </h2>
              <p className="flex items-start gap-2 text-sm text-[#A9B8CC]">
                <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#36C5F0]" aria-hidden="true" />
                <span>{t.officer.aiNote}</span>
              </p>
            </Card>

            <Card className="thor-gold-border">
              <div className="mb-3 flex items-center gap-2">
                <ShieldCheck className="h-5 w-5 text-[#E6B85C]" aria-hidden="true" />
                <h2 className="font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
                  {t.officer.detailActionsTitle}
                </h2>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button type="button" variant="gold" size="sm" onClick={() => handleMissingMutation("Approve Work Order")}>
                  Approve Work Order
                </Button>
                <Button type="button" variant="outline" size="sm" onClick={() => handleMissingMutation("Reject Work Order")}>
                  Reject
                </Button>
                <Button type="button" variant="outline" size="sm" onClick={() => handleMissingMutation("Assign Department")}>
                  Assign Department
                </Button>
                <Button type="button" variant="outline" size="sm" onClick={() => handleMissingMutation("Post Progress Update")}>
                  Update Progress
                </Button>
              </div>
              {actionNotice && (
                <p role="status" className="mt-3 rounded-lg border border-[#E6B85C]/40 bg-[#E6B85C]/10 p-3 text-xs text-[#F4F7FC]">
                  {actionNotice}
                </p>
              )}
            </Card>
          </div>

          <Card>
            <h2 className="mb-3 font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
              Audit & Status History
            </h2>
            {!statusData || statusData.history.length === 0 ? (
              <p className="text-sm text-[#A9B8CC]">No history events recorded.</p>
            ) : (
              <ul className="space-y-2 text-sm">
                {statusData.history.map((item) => (
                  <li key={item.id} className="rounded-lg border border-[#36C5F0]/15 bg-[#07111F]/60 px-3.5 py-2.5">
                    <span className="font-semibold text-[#F4F7FC]">{item.message_en || item.event_type}</span>
                    <span className="ml-2 text-xs text-[#A9B8CC]">
                      ({item.actor_type})
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      )}
    </div>
  );
}

export default function OfficerComplaintDetailPage() {
  return (
    <AppShell>
      <RoleGuard allowedRoles={["officer", "admin"]} workspaceName="Officer Complaint Detail">
        <OfficerComplaintDetailContent />
      </RoleGuard>
    </AppShell>
  );
}
