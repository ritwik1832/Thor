"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, FilePlus2, HelpCircle, ListChecks } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ComplaintStatusBadge, EmptyState, ErrorState, LoadingState } from "@/components/ui/state-views";
import { VoiceAssistant } from "@/components/voice/VoiceAssistant";
import { ApiError } from "@/lib/api/api-client";
import { api } from "@/lib/api/endpoints";
import type { Complaint } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/auth-context";
import { useLocale } from "@/lib/i18n/locale-context";

export default function CitizenHomePage() {
  const { t, locale } = useLocale();
  const { status: authStatus, accessToken, profile } = useAuth();
  const [recent, setRecent] = useState<Complaint[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (authStatus !== "authenticated" || !accessToken) {
      return;
    }
    const controller = new AbortController();
    const id = window.setTimeout(() => {
      setLoading(true);
      setError(null);
      api
        .listComplaints(accessToken, 5, 0, controller.signal)
        .then((rows) => setRecent(rows))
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

  const shortcuts = [
    {
      href: "/citizen/report",
      title: t.citizen.shortcuts.reportTitle,
      desc: t.citizen.shortcuts.reportDesc,
      icon: FilePlus2,
      accent: "text-[#E6B85C] border-[#E6B85C]/40 bg-[#E6B85C]/12",
    },
    {
      href: "/citizen/complaints",
      title: t.citizen.shortcuts.trackTitle,
      desc: t.citizen.shortcuts.trackDesc,
      icon: ListChecks,
      accent: "text-[#36C5F0] border-[#36C5F0]/40 bg-[#36C5F0]/12",
    },
    {
      href: "/#pillars",
      title: t.citizen.shortcuts.helpTitle,
      desc: t.citizen.shortcuts.helpDesc,
      icon: HelpCircle,
      accent: "text-[#36C5F0] border-[#36C5F0]/40 bg-[#36C5F0]/12",
    },
  ];

  return (
    <AppShell>
      <div className="mx-auto max-w-6xl space-y-10 px-4 py-8 sm:px-6 sm:py-12 lg:px-8">
        <section className="text-center">
          <Badge variant="electric" className="mb-3">
            {t.citizen.welcomeEyebrow}
          </Badge>
          <h1 className="font-[family-name:var(--font-display)] text-3xl font-bold tracking-tight text-[#F4F7FC] sm:text-5xl">
            {t.citizen.welcomeTitle}
          </h1>
          <p className="mx-auto mt-3 max-w-2xl text-base leading-relaxed text-[#A9B8CC] sm:text-lg">
            {profile?.full_name ? `${profile.full_name} — ` : ""}
            {t.citizen.welcomeSubtitle}
          </p>
        </section>

        {/* Central Voice Assistant Panel */}
        <VoiceAssistant />

        {/* Accessible Large Shortcuts */}
        <section className="grid grid-cols-1 gap-5 md:grid-cols-3" aria-label="Quick actions">
          {shortcuts.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className="group rounded-2xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#36C5F0]"
              >
                <Card className="h-full bg-[#14243A] transition-transform duration-200 group-hover:-translate-y-0.5">
                  <CardHeader className="mb-0">
                    <span
                      className={`mb-3 inline-flex h-12 w-12 items-center justify-center rounded-xl border ${item.accent}`}
                    >
                      <Icon className="h-6 w-6" aria-hidden="true" />
                    </span>
                    <CardTitle className="flex items-center justify-between text-lg text-[#F4F7FC]">
                      <span>{item.title}</span>
                      <ArrowRight
                        className="h-4 w-4 text-[#36C5F0] transition-transform group-hover:translate-x-1"
                        aria-hidden="true"
                      />
                    </CardTitle>
                    <CardDescription className="text-[#A9B8CC]">{item.desc}</CardDescription>
                  </CardHeader>
                </Card>
              </Link>
            );
          })}
        </section>

        {/* Recent Complaint History */}
        <section className="space-y-4">
          <div className="flex items-center justify-between gap-4">
            <h2 className="font-[family-name:var(--font-display)] text-2xl font-bold text-[#F4F7FC]">
              {t.citizen.recentTitle}
            </h2>
            <Link
              href="/citizen/complaints"
              className="text-sm font-semibold text-[#36C5F0] hover:underline"
            >
              {t.citizen.shortcuts.trackTitle} →
            </Link>
          </div>

          {loading ? (
            <LoadingState />
          ) : error ? (
            <ErrorState message={error} />
          ) : authStatus !== "authenticated" || recent.length === 0 ? (
            <EmptyState
              title={t.citizen.complaintsPage.emptyTitle}
              body={t.citizen.recentEmpty}
              action={
                <Link
                  href={authStatus === "authenticated" ? "/citizen/report" : "/login"}
                  className="inline-flex h-11 items-center rounded-lg bg-[#E6B85C] px-5 text-sm font-semibold text-[#07111F] hover:brightness-105"
                >
                  {authStatus === "authenticated" ? t.citizen.shortcuts.reportTitle : t.common.goToLogin}
                </Link>
              }
            />
          ) : (
            <div className="space-y-3">
              {recent.map((item) => (
                <Link
                  key={item.id}
                  href={`/citizen/complaints/${item.id}`}
                  className="block rounded-xl border border-[#36C5F0]/20 bg-[#14243A] p-4 transition-colors hover:border-[#36C5F0]/55"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-xs font-semibold text-[#36C5F0]">
                      {item.reference_code}
                    </span>
                    <ComplaintStatusBadge status={item.status} />
                  </div>
                  <p className="mt-2 line-clamp-2 text-sm text-[#F4F7FC]">
                    {(locale === "te" ? item.description_te : item.description_en) ||
                      item.description_en ||
                      item.description_te ||
                      item.original_transcript}
                  </p>
                </Link>
              ))}
            </div>
          )}
        </section>
      </div>
    </AppShell>
  );
}
