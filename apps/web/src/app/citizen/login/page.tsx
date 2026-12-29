"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { AlertTriangle, LogIn, ShieldCheck, UserCheck, UserPlus } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/lib/auth/auth-context";
import { publicEnv } from "@/lib/env";
import { useLocale } from "@/lib/i18n/locale-context";

export default function CitizenLoginPage() {
  const router = useRouter();
  const { locale } = useLocale();
  const isTe = locale === "te";
  const { signIn, signUpCitizen, status, role } = useAuth();
  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setNotice(null);
    setSubmitting(true);
    try {
      if (mode === "signin") {
        await signIn(email.trim(), password);
        router.push("/citizen/home");
      } else {
        const msg = await signUpCitizen(email.trim(), password, fullName.trim() || undefined);
        setNotice(msg);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Citizen authentication failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AppShell>
      <div className="mx-auto max-w-lg px-4 py-12 sm:py-20">
        <Card className="thor-glass thor-gold-border p-6 sm:p-8 space-y-5">
          <div className="text-center">
            <span className="mx-auto mb-3 inline-flex h-12 w-12 items-center justify-center rounded-xl border border-[#36C5F0]/40 bg-[#101D30] text-[#36C5F0]">
              <UserCheck className="h-6 w-6" aria-hidden="true" />
            </span>
            <Badge variant="electric" className="mb-2">
              {isTe ? "పౌర పోర్టల్" : "Citizen Portal"}
            </Badge>
            <h1 className="font-[family-name:var(--font-display)] text-2xl font-bold text-[#F4F7FC]">
              {isTe ? "THOR SOLUTIONS పౌర లాగిన్" : "Citizen Login — THOR SOLUTIONS"}
            </h1>
            <p className="mt-2 text-sm text-[#A9B8CC]">
              {isTe
                ? "తెలుగు లేదా ఇంగ్లీష్‌లో ఫిర్యాదులను నమోదు చేసి, ట్రాక్ చేయండి."
                : "Sign in or register to submit voice complaints, track status, and receive updates."}
            </p>
          </div>

          {!publicEnv.isSupabaseConfigured && (
            <div className="flex items-start gap-2.5 rounded-xl border border-[#E6B85C]/40 bg-[#E6B85C]/10 p-3.5 text-xs text-[#F4F7FC]">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[#E6B85C]" aria-hidden="true" />
              <p>Supabase Auth is not configured in apps/web/.env.local.</p>
            </div>
          )}

          {status === "authenticated" && (
            <div className="rounded-xl border border-emerald-400/40 bg-emerald-500/10 p-3 text-center text-sm text-emerald-200">
              Signed in as <Badge variant="success" className="ml-1 uppercase">{role}</Badge>{" "}
              <Link href="/citizen/home" className="ml-2 underline text-[#36C5F0]">
                Go to Citizen Home
              </Link>
            </div>
          )}

          {error && (
            <div role="alert" className="rounded-xl border border-rose-400/40 bg-rose-950/40 p-3 text-sm text-rose-100">
              {error}
            </div>
          )}
          {notice && (
            <div role="status" className="rounded-xl border border-emerald-400/40 bg-emerald-950/40 p-3 text-sm text-emerald-100">
              {notice}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "signup" && (
              <div>
                <label htmlFor="cit-name" className="mb-1.5 block text-sm font-medium text-[#F4F7FC]">
                  {isTe ? "పూర్తి పేరు" : "Full Name"}
                </label>
                <input
                  id="cit-name"
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="h-12 w-full rounded-xl border border-[#36C5F0]/35 bg-[#07111F] px-4 text-base text-[#F4F7FC]"
                />
              </div>
            )}
            <div>
              <label htmlFor="cit-email" className="mb-1.5 block text-sm font-medium text-[#F4F7FC]">
                {isTe ? "ఇమెయిల్ చిరునామా" : "Email address"}
              </label>
              <input
                id="cit-email"
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="h-12 w-full rounded-xl border border-[#36C5F0]/35 bg-[#07111F] px-4 text-base text-[#F4F7FC]"
              />
            </div>
            <div>
              <label htmlFor="cit-password" className="mb-1.5 block text-sm font-medium text-[#F4F7FC]">
                {isTe ? "పాస్‌వర్డ్" : "Password"}
              </label>
              <input
                id="cit-password"
                type="password"
                required
                minLength={6}
                autoComplete={mode === "signin" ? "current-password" : "new-password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="h-12 w-full rounded-xl border border-[#36C5F0]/35 bg-[#07111F] px-4 text-base text-[#F4F7FC]"
              />
            </div>

            <Button
              type="submit"
              variant="gold"
              size="lg"
              disabled={submitting || !publicEnv.isSupabaseConfigured}
              className="w-full"
            >
              {mode === "signin" ? (
                <>
                  <LogIn className="h-4 w-4" aria-hidden="true" />
                  <span>{submitting ? "Signing in…" : isTe ? "పౌర లాగిన్" : "Sign In as Citizen"}</span>
                </>
              ) : (
                <>
                  <UserPlus className="h-4 w-4" aria-hidden="true" />
                  <span>{submitting ? "Creating…" : isTe ? "ఖాతా సృష్టించండి" : "Create Citizen Account"}</span>
                </>
              )}
            </Button>
          </form>

          <button
            type="button"
            onClick={() => {
              setMode(mode === "signin" ? "signup" : "signin");
              setError(null);
              setNotice(null);
            }}
            className="block w-full text-center text-sm font-medium text-[#36C5F0] hover:underline cursor-pointer"
          >
            {mode === "signin"
              ? isTe
                ? "కొత్త పౌరుడా? ఖాతా సృష్టించండి"
                : "New citizen? Create an account"
              : isTe
                ? "ఇప్పటికే ఖాతా ఉందా? సైన్ ఇన్ చేయండి"
                : "Already registered? Sign in"}
          </button>

          <div className="flex items-center justify-between border-t border-[#36C5F0]/15 pt-4 text-xs text-[#A9B8CC]">
            <span className="inline-flex items-center gap-1">
              <ShieldCheck className="h-3.5 w-3.5 text-[#36C5F0]" aria-hidden="true" />
              Supabase Auth + RLS
            </span>
            <Link href="/officer/login" className="text-[#E6B85C] hover:underline">
              Officer / Admin Login →
            </Link>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
