import { Building2, CheckCircle2, HeartPulse, Trees } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { LandingCopy } from "@/lib/content";

const PILLAR_ICONS = {
  urban: Building2,
  rural: Trees,
  health: HeartPulse,
} as const;

export function PillarsSection({ copy }: { copy: LandingCopy["pillars"] }) {
  return (
    <section id="pillars" className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
      <div className="max-w-2xl">
        <Badge variant="electric">{copy.eyebrow}</Badge>
        <h2 className="mt-4 font-[family-name:var(--font-display)] text-3xl font-bold tracking-tight text-slate-50 sm:text-4xl">
          {copy.title}
        </h2>
        <p className="mt-3 text-base leading-relaxed text-slate-300">{copy.subtitle}</p>
      </div>

      <div className="mt-12 grid grid-cols-1 gap-6 md:grid-cols-3">
        {copy.items.map((pillar) => {
          const Icon = PILLAR_ICONS[pillar.id];
          const isHealth = pillar.id === "health";
          return (
            <Card key={pillar.id} className="flex flex-col justify-between">
              <CardHeader>
                <div className="mb-2 flex items-center justify-between gap-2">
                  <span
                    className={`inline-flex h-12 w-12 items-center justify-center rounded-xl border ${
                      isHealth
                        ? "border-amber-300/40 bg-amber-400/12 text-amber-300"
                        : "border-sky-400/40 bg-sky-400/12 text-sky-300"
                    }`}
                  >
                    <Icon className="h-6 w-6" aria-hidden="true" />
                  </span>
                  <Badge variant={isHealth ? "gold" : "neutral"}>{pillar.badge}</Badge>
                </div>
                <CardTitle>{pillar.title}</CardTitle>
                <CardDescription>{pillar.description}</CardDescription>
              </CardHeader>

              <CardContent>
                <ul className="space-y-2 border-t border-sky-400/15 pt-4">
                  {pillar.examples.map((example) => (
                    <li key={example} className="flex items-center gap-2 text-sm text-slate-200">
                      <CheckCircle2 className="h-4 w-4 shrink-0 text-sky-300" aria-hidden="true" />
                      <span>{example}</span>
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </section>
  );
}
