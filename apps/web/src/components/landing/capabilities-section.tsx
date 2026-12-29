import { Accessibility, Lock, Mic, UserCheck } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { LandingCopy } from "@/lib/content";

const CAPABILITY_ICONS = {
  voice: Mic,
  approval: UserCheck,
  privacy: Lock,
  access: Accessibility,
} as const;

export function CapabilitiesSection({ copy }: { copy: LandingCopy["capabilities"] }) {
  return (
    <section
      id="principles"
      className="border-y border-sky-400/15 bg-[#071126]/75 py-20"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="max-w-2xl">
          <Badge variant="gold">{copy.eyebrow}</Badge>
          <h2 className="mt-4 font-[family-name:var(--font-display)] text-3xl font-bold tracking-tight text-slate-50 sm:text-4xl">
            {copy.title}
          </h2>
          <p className="mt-3 text-base leading-relaxed text-slate-300">{copy.subtitle}</p>
        </div>

        <div className="mt-12 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {copy.items.map((item) => {
            const Icon = CAPABILITY_ICONS[item.id];
            return (
              <Card key={item.id} className="bg-[#0b1832]/75">
                <CardHeader className="mb-0">
                  <span className="mb-3 inline-flex h-11 w-11 items-center justify-center rounded-lg border border-sky-400/35 bg-sky-400/10 text-sky-300">
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </span>
                  <CardTitle className="text-lg">{item.title}</CardTitle>
                  <CardDescription>{item.description}</CardDescription>
                </CardHeader>
              </Card>
            );
          })}
        </div>
      </div>
    </section>
  );
}
