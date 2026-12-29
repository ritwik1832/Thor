import { BrandEmblem } from "@/components/layout/brand-emblem";
import type { LandingCopy } from "@/lib/content";

export function Footer({ copy }: { copy: LandingCopy["footer"] }) {
  return (
    <footer className="border-t border-sky-400/15 bg-[#030712]">
      <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-6 px-4 py-10 sm:flex-row sm:items-center sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          <BrandEmblem className="h-9 w-9" />
          <div>
            <p className="font-[family-name:var(--font-display)] text-sm font-bold tracking-wide text-slate-100">
              THOR <span className="text-amber-300">SOLUTIONS</span>
            </p>
            <p className="text-xs text-slate-300">
              {copy.team} · {copy.category}
            </p>
          </div>
        </div>

        <div className="text-left text-xs leading-relaxed text-slate-400 sm:text-right">
          <p className="font-medium text-sky-300/90">{copy.status}</p>
          <p>{copy.copyright}</p>
        </div>
      </div>
    </footer>
  );
}
