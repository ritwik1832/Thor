"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { AlertTriangle, Building2, LogIn, ShieldAlert } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/lib/auth/auth-context";
import { publicEnv } from "@/lib/env";

export default function OfficerLoginPage() {
  const router = useRouter();
  const { signIn, signOut, status, role } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const awaitingRoleCheckRef = useRef(false);

  useEffect(() => {
    if (!awaitingRoleCheckRef.current || status !== "authenticated") {
      return;
    }
    awaitingRoleCheckRef.current = false;
    if (role === "officer") {
      router.push("/officer/dashboard");
      return;
    }
    if (role === "admin") {
      router.push("/thor/command-center");
      return;
    }
    void signOut().then(() => {
      setError(
        "Access denied: this account has role 'citizen'. Officer and Administrator accounts must be provisioned by an authorized administrator.",
      );
    });
  }, [status, role, router, signOut]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    awaitingRoleCheckRef.current = true;
    try {
      // signIn fetches backend-verified role via FastAPI GET /api/v1/profiles/me
      await signIn(email.trim(), password);
    } catch (err) {
      awaitingRoleCheckRef.current = false;
      setError(err instanceof Error ? err.message : "Officer authentication failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AppShell>
      <div className="mx-auto max-w-lg px-4 py-12 sm:py-20">
        <Card className="thor-glass thor-gold-border p-6 sm:p-8 space-y-5">
          <div className="text-center">
            <span className="mx-auto mb-3 inline-flex h-12 w-12 items-center justify-center rounded-xl border border-[#E6B85C]/45 bg-[#101D30] text-[#E6B85C]">
              <Building2 className="h-6 w-6" aria-hidden="true" />
            </span>
            <Badge variant="gold" className="mb-2">
              Authorized Personnel Only
            </Badge>
            <h1 className="font-[family-name:var(--font-display)] text-2xl font-bold text-[#F4F7FC]">
              Government Officer &amp; Admin Login
            </h1>
            <p className="mt-2 text-sm text-[#A9B8CC]">
              THOR SOLUTIONS · Role-verified access to assigned department complaints, approvals,
              and command consoles.
            </p>
          </div>

          <div className="flex items-start gap-2.5 rounded-xl border border-[#36C5F0]/30 bg-[#07111F]/70 p-3 text-xs leading-relaxed text-[#A9B8CC]">
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-[#36C5F0]" aria-hidden="true" />
            <p>
              Public officer registration is <strong className="text-[#F4F7FC]">disabled</strong>.
              Officer and Administrator privileges are assigned strictly server-side and verified by
              FastAPI + PostgreSQL RLS.
            </p>
          </div>

          {!publicEnv.isSupabaseConfigured && (
            <div className="flex items-start gap-2.5 rounded-xl border border-[#E6B85C]/40 bg-[#E6B85C]/10 p-3.5 text-xs text-[#F4F7FC]">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[#E6B85C]" aria-hidden="true" />
              <p>Supabase Auth is not configured in apps/web/.env.local.</p>
            </div>
          )}

          {status === "authenticated" && (role === "officer" || role === "admin") && (
            <div className="rounded-xl border border-emerald-400/40 bg-emerald-500/10 p-3 text-center text-sm text-emerald-200">
              Verified role: <Badge variant="success" className="ml-1 uppercase">{role}</Badge>{" "}
              <Link
                href={role === "admin" ? "/thor/command-center" : "/officer/dashboard"}
                className="ml-2 underline text-[#36C5F0]"
              >
                Open Workspace →
              </Link>
            </div>
          )}

          {error && (
            <div role="alert" className="rounded-xl border border-rose-400/40 bg-rose-950/40 p-3 text-sm text-rose-100">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="off-email" className="mb-1.5 block text-sm font-medium text-[#F4F7FC]">
                Official Email Address
              </label>
              <input
                id="off-email"
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="h-12 w-full rounded-xl border border-[#E6B85C]/35 bg-[#07111F] px-4 text-base text-[#F4F7FC]"
              />
            </div>
            <div>
              <label htmlFor="off-password" className="mb-1.5 block text-sm font-medium text-[#F4F7FC]">
                Password
              </label>
              <input
                id="off-password"
                type="password"
                required
                minLength={6}
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="h-12 w-full rounded-xl border border-[#E6B85C]/35 bg-[#07111F] px-4 text-base text-[#F4F7FC]"
              />
            </div>

            <Button
              type="submit"
              variant="gold"
              size="lg"
              disabled={submitting || !publicEnv.isSupabaseConfigured}
              className="w-full"
            >
              <LogIn className="h-4 w-4" aria-hidden="true" />
              <span>{submitting ? "Verifying authority…" : "Sign In to Official Portal"}</span>
            </Button>
          </form>

          <div className="flex items-center justify-between border-t border-[#36C5F0]/15 pt-4 text-xs text-[#A9B8CC]">
            <span>No default admin passwords</span>
            <Link href="/citizen/login" className="text-[#36C5F0] hover:underline">
              ← Citizen Login
            </Link>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
