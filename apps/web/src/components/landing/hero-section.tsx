import { ArrowRight, Layers, ShieldAlert, Zap } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { SystemStatusPill } from "@/components/landing/system-status-pill";
import { cn } from "@/lib/utils";
import type { LandingCopy } from "@/lib/content";

export function HeroSection({ copy }: { copy: LandingCopy["hero"] }) {
  return (
    <section
      id="top"
      className="relative overflow-hidden border-b border-sky-400/15 bg-gradient-to-b from-[#040916] via-[#07142e] to-[#040916]"
    >
      {/* Subtle storm-aurora ambient glows */}
      <div
        aria-hidden="true"
        className="animate-aurora-drift pointer-events-none absolute -top-32 left-1/2 h-[420px] w-[720px] -translate-x-1/2 rounded-full bg-sky-500/16 blur-[120px]"
      />
      <div
        aria-hidden="true"
        className="animate-aurora-drift-slow pointer-events-none absolute right-[-10%] bottom-0 h-[320px] w-[420px] rounded-full bg-amber-400/12 blur-[110px]"
      />
      <div aria-hidden="true" className="storm-grid pointer-events-none absolute inset-0 opacity-60" />

      {/* Subtle geometric lightning energy arcs (decorative only) */}
      <svg
        aria-hidden="true"
        viewBox="0 0 1200 420"
        fill="none"
        className="animate-lightning-pulse pointer-events-none absolute inset-x-0 top-0 mx-auto h-full w-full max-w-7xl opacity-35"
      >
        <path
          d="M140 0 L195 110 L165 128 L235 265"
          stroke="#38bdf8"
          strokeWidth="1.4"
          strokeLinecap="round"
        />
        <path
          d="M1040 0 L980 96 L1018 118 L948 250"
          stroke="#f5c451"
          strokeWidth="1.2"
          strokeLinecap="round"
        />
      </svg>

      <div className="relative mx-auto max-w-7xl px-4 py-20 sm:px-6 sm:py-28 lg:px-8">
        <div className="mx-auto max-w-4xl text-center">
          <div className="mb-6 flex flex-wrap items-center justify-center gap-3">
            <Badge variant="electric">
              <Zap className="h-3.5 w-3.5 text-amber-300" aria-hidden="true" />
              <span>{copy.eyebrow}</span>
            </Badge>
            <SystemStatusPill />
          </div>

          <h1 className="font-[family-name:var(--font-display)] text-4xl font-bold tracking-tight text-slate-50 sm:text-6xl lg:text-7xl">
            <span className="block">{copy.titleLine1}</span>
            <span className="text-storm-gold mt-1 block">{copy.titleAccent}</span>
          </h1>

          <p className="mt-5 text-base font-medium tracking-wide text-amber-200/95 sm:text-lg">
            {copy.teluguTagline}
          </p>

          <p className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-slate-200 sm:text-lg">
            {copy.description}
          </p>

          <div className="mt-9 flex flex-col items-center justify-center gap-3 sm:flex-row sm:flex-wrap">
            <a href="/citizen/login" className={cn(buttonVariants({ variant: "gold", size: "lg" }), "w-full sm:w-auto")}>
              <span>Citizen Login</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </a>
            <a
              href="/officer/login"
              className={cn(buttonVariants({ variant: "primary", size: "lg" }), "w-full sm:w-auto")}
            >
              <span>Government Officer Login</span>
            </a>
            <a
              href="/officer/login?mode=admin"
              className={cn(buttonVariants({ variant: "outline", size: "lg" }), "w-full sm:w-auto")}
            >
              <Layers className="h-4 w-4 text-sky-300" aria-hidden="true" />
              <span>Administrator Login</span>
            </a>
          </div>
          <div className="mt-4 flex flex-wrap items-center justify-center gap-5 text-xs font-semibold text-[#A9B8CC]">
            <a href="/citizen/home" className="hover:text-[#36C5F0] underline-offset-4 hover:underline">
              Voice Portal
            </a>
            <a href="/directory" className="hover:text-[#E6B85C] underline-offset-4 hover:underline">
              Offline Helpline Directory
            </a>
            <a href="/thor/command-center" className="hover:text-[#36C5F0] underline-offset-4 hover:underline">
              THOR Command Centre
            </a>
            <a href="/officer/dashboard" className="hover:text-[#36C5F0] underline-offset-4 hover:underline">
              Officer Dashboard
            </a>
          </div>

          <div className="mx-auto mt-10 flex max-w-3xl items-start gap-3 rounded-xl border border-amber-300/30 bg-[#0d1c38]/85 px-4 py-3.5 text-left text-sm text-amber-100 shadow-[0_0_24px_rgba(245,196,81,0.08)]">
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber-300" aria-hidden="true" />
            <p className="leading-relaxed">{copy.phaseNotice}</p>
          </div>
        </div>

        {/* Summary command strip */}
        <dl className="mx-auto mt-14 grid max-w-4xl grid-cols-1 gap-4 sm:grid-cols-3">
          {copy.metrics.map((metric) => (
            <div
              key={metric.label}
              className="rounded-xl border border-sky-400/20 bg-[#0a162e]/85 px-5 py-4 text-center backdrop-blur-sm"
            >
              <dt className="text-xs font-semibold tracking-wider text-sky-300 uppercase">
                {metric.label}
              </dt>
              <dd className="mt-1.5 font-[family-name:var(--font-display)] text-2xl font-bold text-slate-50">
                {metric.value}
              </dd>
              <p className="mt-1 text-xs text-slate-300">{metric.hint}</p>
            </div>
          ))}
        </dl>
      </div>
    </section>
  );
}
