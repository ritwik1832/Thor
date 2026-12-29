import { Badge } from "@/components/ui/badge";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { LandingCopy } from "@/lib/content";

export function ArchitectureSection({ copy }: { copy: LandingCopy["architecture"] }) {
  return (
    <section id="architecture" className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div className="max-w-2xl">
          <Badge variant="electric">{copy.eyebrow}</Badge>
          <h2 className="mt-4 font-[family-name:var(--font-display)] text-3xl font-bold tracking-tight text-slate-50 sm:text-4xl">
            {copy.title}
          </h2>
          <p className="mt-3 text-base leading-relaxed text-slate-300">{copy.subtitle}</p>
        </div>
        <Badge variant="neutral" className="self-start md:self-auto">
          {copy.disclaimer}
        </Badge>
      </div>

      <div className="mt-12 grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-4">
        {copy.stages.map((stage) => (
          <Card key={stage.step} className="relative overflow-hidden">
            <span
              aria-hidden="true"
              className="pointer-events-none absolute -top-2 right-3 font-[family-name:var(--font-display)] text-6xl font-bold text-sky-400/10"
            >
              {stage.step}
            </span>
            <CardHeader className="mb-0">
              <div className="mb-2 flex items-center justify-between gap-2">
                <span className="font-[family-name:var(--font-display)] text-sm font-bold tracking-widest text-amber-300">
                  STEP {stage.step}
                </span>
                <Badge variant="neutral" className="text-[11px]">
                  {stage.status}
                </Badge>
              </div>
              <CardTitle className="text-lg">{stage.title}</CardTitle>
              <p className="text-xs font-semibold tracking-wide text-sky-300 uppercase">
                {stage.tech}
              </p>
              <CardDescription className="pt-1">{stage.description}</CardDescription>
            </CardHeader>
          </Card>
        ))}
      </div>
    </section>
  );
}
