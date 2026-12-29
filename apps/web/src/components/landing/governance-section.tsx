import { CheckCircle2, ShieldCheck } from "lucide-react";
import type { LandingCopy } from "@/lib/content";

export function GovernanceSection({ copy }: { copy: LandingCopy["governance"] }) {
  return (
    <section id="governance" className="mx-auto max-w-7xl px-4 pb-20 sm:px-6 lg:px-8">
      <div className="rounded-3xl border border-amber-300/35 bg-gradient-to-br from-[#0d1c3a] via-[#09152d] to-[#131f3a] p-8 shadow-[0_0_48px_rgba(245,196,81,0.1)] sm:p-10">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-start lg:gap-10">
          <div className="inline-flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl border border-amber-300/45 bg-amber-400/12 text-amber-300">
            <ShieldCheck className="h-7 w-7" aria-hidden="true" />
          </div>

          <div className="flex-1 space-y-4">
            <h2 className="font-[family-name:var(--font-display)] text-2xl font-bold text-slate-50 sm:text-3xl">
              {copy.title}
            </h2>
            <p className="max-w-3xl text-base leading-relaxed text-slate-200">{copy.body}</p>
            <ul className="grid grid-cols-1 gap-3 pt-2 md:grid-cols-3">
              {copy.points.map((point) => (
                <li
                  key={point}
                  className="flex items-start gap-2.5 rounded-xl border border-sky-400/20 bg-[#040916]/55 p-4 text-sm leading-relaxed text-slate-200"
                >
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" aria-hidden="true" />
                  <span>{point}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}
