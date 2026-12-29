"use client";

import { AlertCircle, Inbox, Loader2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import type { ComplaintStatus, PriorityLevel } from "@/lib/api/types";
import { useLocale } from "@/lib/i18n/locale-context";

export function ComplaintStatusBadge({ status }: { status: ComplaintStatus }) {
  const { t } = useLocale();
  const variant =
    status === "resolved" || status === "closed"
      ? "success"
      : status === "rejected"
        ? "offline"
        : status === "awaiting_approval" || status === "in_progress"
          ? "gold"
          : "electric";
  return <Badge variant={variant}>{t.statuses[status] ?? status}</Badge>;
}

export function PriorityBadge({ priority }: { priority: PriorityLevel }) {
  const { t } = useLocale();
  const variant =
    priority === "critical"
      ? "offline"
      : priority === "high"
        ? "gold"
        : priority === "medium"
          ? "electric"
          : "neutral";
  return <Badge variant={variant}>{t.priorities[priority] ?? priority}</Badge>;
}

export function LoadingState({ message }: { message?: string }) {
  const { t } = useLocale();
  return (
    <div
      role="status"
      aria-live="polite"
      className="flex flex-col items-center justify-center gap-3 rounded-2xl border border-[#36C5F0]/20 bg-[#101D30]/70 px-6 py-14 text-center"
    >
      <Loader2 className="h-7 w-7 animate-spin text-[#36C5F0]" aria-hidden="true" />
      <p className="text-sm font-medium text-[#A9B8CC]">{message ?? t.common.loading}</p>
    </div>
  );
}

export function EmptyState({
  title,
  body,
  action,
}: {
  title: string;
  body: string;
  action?: React.ReactNode;
}) {
  return (
    <Card className="flex flex-col items-center justify-center gap-3 py-12 text-center">
      <span className="inline-flex h-12 w-12 items-center justify-center rounded-xl border border-[#36C5F0]/30 bg-[#101D30] text-[#36C5F0]">
        <Inbox className="h-6 w-6" aria-hidden="true" />
      </span>
      <h3 className="font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
        {title}
      </h3>
      <p className="max-w-md text-sm leading-relaxed text-[#A9B8CC]">{body}</p>
      {action && <div className="pt-2">{action}</div>}
    </Card>
  );
}

export function ErrorState({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  const { t } = useLocale();
  return (
    <div
      role="alert"
      className="flex flex-col items-start gap-3 rounded-2xl border border-rose-400/40 bg-rose-950/35 p-5 text-left sm:flex-row sm:items-center sm:justify-between"
    >
      <div className="flex items-start gap-3">
        <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-300" aria-hidden="true" />
        <p className="text-sm leading-relaxed text-rose-100">{message}</p>
      </div>
      {onRetry && (
        <Button type="button" variant="outline" size="sm" onClick={onRetry} className="shrink-0">
          {t.common.retry}
        </Button>
      )}
    </div>
  );
}
