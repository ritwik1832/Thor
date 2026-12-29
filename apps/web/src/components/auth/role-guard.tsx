"use client";

import Link from "next/link";
import { Lock, ShieldAlert } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import type { UserRole } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/auth-context";
import { useLocale } from "@/lib/i18n/locale-context";
import { cn } from "@/lib/utils";

interface RoleGuardProps {
  allowedRoles: readonly UserRole[];
  workspaceName: string;
  children: React.ReactNode;
}

/**
 * Protects Officer & THOR Command routes using BACKEND-verified profile roles.
 * Never grants access from unverified client state, query params, or metadata.
 */
export function RoleGuard({ allowedRoles, workspaceName, children }: RoleGuardProps) {
  const { status, role, profile } = useAuth();
  const { t } = useLocale();

  if (status === "loading") {
    return (
      <div className="mx-auto max-w-2xl px-4 py-20 text-center" role="status" aria-live="polite">
        <p className="text-base text-[#A9B8CC]">{t.common.loading}</p>
      </div>
    );
  }

  if (status === "unconfigured" || status === "unauthenticated" || status === "error") {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16">
        <Card className="thor-gold-border text-center">
          <div className="mx-auto mb-4 inline-flex h-14 w-14 items-center justify-center rounded-2xl border border-[#E6B85C]/45 bg-[#E6B85C]/12 text-[#E6B85C]">
            <Lock className="h-7 w-7" aria-hidden="true" />
          </div>
          <Badge variant="gold" className="mb-3">
            {workspaceName}
          </Badge>
          <h1 className="font-[family-name:var(--font-display)] text-2xl font-bold text-[#F4F7FC]">
            {t.common.accessDeniedTitle}
          </h1>
          <p className="mx-auto mt-3 max-w-lg text-sm leading-relaxed text-[#A9B8CC]">
            {status === "unconfigured"
              ? t.auth.unconfiguredBody
              : t.common.signInRequired}{" "}
            {t.common.accessDeniedBody}
          </p>
          <div className="mt-7 flex flex-col justify-center gap-3 sm:flex-row">
            <Link href="/login" className={cn(buttonVariants({ variant: "gold" }))}>
              {t.common.goToLogin}
            </Link>
            <Link href="/citizen/home" className={cn(buttonVariants({ variant: "outline" }))}>
              {t.common.goToCitizen}
            </Link>
          </div>
        </Card>
      </div>
    );
  }

  if (!role || !allowedRoles.includes(role) || !profile?.is_active) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16">
        <Card className="border-rose-400/40 text-center">
          <div className="mx-auto mb-4 inline-flex h-14 w-14 items-center justify-center rounded-2xl border border-rose-400/40 bg-rose-500/12 text-rose-300">
            <ShieldAlert className="h-7 w-7" aria-hidden="true" />
          </div>
          <h1 className="font-[family-name:var(--font-display)] text-2xl font-bold text-[#F4F7FC]">
            {t.common.accessDeniedTitle}
          </h1>
          <p className="mx-auto mt-3 max-w-lg text-sm leading-relaxed text-[#A9B8CC]">
            {t.common.accessDeniedBody}
          </p>
          <p className="mt-2 text-xs text-[#36C5F0]">
            Verified role: <span className="font-semibold uppercase">{role ?? "none"}</span>
          </p>
          <div className="mt-7 flex justify-center">
            <Link href="/citizen/home" className={cn(buttonVariants({ variant: "primary" }))}>
              {t.common.goToCitizen}
            </Link>
          </div>
        </Card>
      </div>
    );
  }

  return <>{children}</>;
}
