"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { AlertTriangle, Lock, LogIn, UserPlus } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/lib/auth/auth-context";
import { publicEnv } from "@/lib/env";
import { useLocale } from "@/lib/i18n/locale-context";

export default function LoginPage() {
  const router = useRouter();
  const { t } = useLocale();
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
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AppShell>
      <div className="mx-auto max-w-lg px-4 py-12 sm:py-20">
        <Card className="thor-glass thor-gold-border p-6 sm:p-8">
          <div className="mb-6 text-center">
            <span className="mx-auto mb-3 inline-flex h-12 w-12 items-center justify-center rounded-xl border border-[#36C5F0]/40 bg-[#101D30] text-[#36C5F0]">
              <Lock className="h-6 w-6" aria-hidden="true" />
            </span>
            <h1 className="font-[family-name:var(--font-display)] text-2xl font-bold text-[#F4F7FC]">
              {t.auth.title}
            </h1>
            <p className="mt-2 text-sm text-[#A9B8CC]">{t.auth.subtitle}</p>
          </div>

          {!publicEnv.isSupabaseConfigured && (
            <div className="mb-5 flex items-start gap-2.5 rounded-xl border border-[#E6B85C]/40 bg-[#E6B85C]/10 p-3.5 text-xs leading-relaxed text-[#F4F7FC]">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[#E6B85C]" aria-hidden="true" />
              <div>
                <p className="font-semibold text-[#E6B85C]">{t.auth.unconfiguredTitle}</p>
                <p className="mt-1 text-[#A9B8CC]">{t.auth.unconfiguredBody}</p>
              </div>
            </div>
          )}

          {status === "authenticated" && (
            <div className="mb-5 rounded-xl border border-emerald-400/40 bg-emerald-500/10 p-3.5 text-center text-sm text-emerald-200">
              Signed in with backend-verified role:{" "}
              <Badge variant="success" className="ml-1 uppercase">
                {role}
              </Badge>
            </div>
          )}

          {error && (
            <div role="alert" className="mb-4 rounded-xl border border-rose-400/40 bg-rose-950/40 p-3 text-sm text-rose-100">
              {error}
            </div>
          )}

          {notice && (
            <div role="status" className="mb-4 rounded-xl border border-emerald-400/40 bg-emerald-950/40 p-3 text-sm text-emerald-100">
              {notice}
            </div>
          )}

          <div className="mb-5 grid grid-cols-2 gap-2 text-center text-xs font-semibold">
            <a
              href="/citizen/login"
              className="rounded-lg border border-[#36C5F0]/40 bg-[#101D30] py-2 text-[#36C5F0] hover:bg-[#36C5F0]/15"
            >
              Citizen Login →
            </a>
            <a
              href="/officer/login"
              className="rounded-lg border border-[#E6B85C]/40 bg-[#101D30] py-2 text-[#E6B85C] hover:bg-[#E6B85C]/15"
            >
              Officer / Admin →
            </a>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "signup" && (
              <div>
                <label htmlFor="auth-name" className="mb-1.5 block text-sm font-medium text-[#F4F7FC]">
                  Full Name
                </label>
                <input
                  id="auth-name"
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="h-12 w-full rounded-xl border border-[#36C5F0]/35 bg-[#07111F] px-4 text-base text-[#F4F7FC] focus-visible:border-[#36C5F0] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#36C5F0]/60"
                />
              </div>
            )}

            <div>
              <label htmlFor="auth-email" className="mb-1.5 block text-sm font-medium text-[#F4F7FC]">
                {t.auth.emailLabel}
              </label>
              <input
                id="auth-email"
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="h-12 w-full rounded-xl border border-[#36C5F0]/35 bg-[#07111F] px-4 text-base text-[#F4F7FC] focus-visible:border-[#36C5F0] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#36C5F0]/60"
              />
            </div>

            <div>
              <label htmlFor="auth-password" className="mb-1.5 block text-sm font-medium text-[#F4F7FC]">
                {t.auth.passwordLabel}
              </label>
              <input
                id="auth-password"
                type="password"
                required
                minLength={6}
                autoComplete={mode === "signin" ? "current-password" : "new-password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="h-12 w-full rounded-xl border border-[#36C5F0]/35 bg-[#07111F] px-4 text-base text-[#F4F7FC] focus-visible:border-[#36C5F0] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#36C5F0]/60"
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
                  <span>{submitting ? t.common.loading : t.auth.signInBtn}</span>
                </>
              ) : (
                <>
                  <UserPlus className="h-4 w-4" aria-hidden="true" />
                  <span>{submitting ? t.common.loading : t.auth.signUpBtn}</span>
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
            className="mt-5 block w-full text-center text-sm font-medium text-[#36C5F0] hover:underline cursor-pointer"
          >
            {mode === "signin" ? t.auth.switchToSignUp : t.auth.switchToSignIn}
          </button>

          <p className="mt-5 border-t border-[#36C5F0]/15 pt-4 text-center text-xs leading-relaxed text-[#A9B8CC]">
            {t.auth.noDefaultAdminNote}
          </p>
        </Card>
      </div>
    </AppShell>
  );
}
