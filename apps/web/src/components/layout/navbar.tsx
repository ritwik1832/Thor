"use client";

import { Globe } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { BrandEmblem } from "@/components/layout/brand-emblem";
import type { LandingCopy, SupportedLocale } from "@/lib/content";

interface NavbarProps {
  copy: LandingCopy["nav"];
  locale: SupportedLocale;
  onLocaleChange: (next: SupportedLocale) => void;
}

export function Navbar({ copy, locale, onLocaleChange }: NavbarProps) {
  return (
    <header className="sticky top-0 z-40 border-b border-sky-400/15 bg-[#040916]/85 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-8">
        <a
          href="#top"
          className="flex items-center gap-3 rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400"
        >
          <BrandEmblem />
          <div className="leading-tight">
            <span className="block font-[family-name:var(--font-display)] text-lg font-bold tracking-wide text-slate-50">
              PRAJAVOICE <span className="text-amber-300">360</span>
            </span>
            <span className="block text-[11px] font-medium tracking-wider text-sky-300/90 uppercase">
              {copy.brandSubtitle}
            </span>
          </div>
        </a>

        <nav
          aria-label="Primary navigation"
          className="hidden items-center gap-6 text-sm font-medium text-slate-200 md:flex"
        >
          <a href="#pillars" className="transition-colors hover:text-sky-300">
            {copy.pillars}
          </a>
          <a href="#principles" className="transition-colors hover:text-sky-300">
            {copy.capabilities}
          </a>
          <a href="#architecture" className="transition-colors hover:text-sky-300">
            {copy.architecture}
          </a>
          <a href="#governance" className="transition-colors hover:text-amber-300">
            {copy.governance}
          </a>
        </nav>

        <div className="flex items-center gap-3">
          <Badge variant="gold" className="hidden sm:inline-flex">
            {copy.phaseBadge}
          </Badge>

          <div
            role="group"
            aria-label="Interface language"
            className="inline-flex items-center rounded-lg border border-sky-400/30 bg-[#0b1832] p-0.5"
          >
            <Globe className="mx-2 h-3.5 w-3.5 text-sky-300" aria-hidden="true" />
            <button
              type="button"
              onClick={() => onLocaleChange("en")}
              aria-pressed={locale === "en"}
              className={`rounded-md px-2.5 py-1 text-xs font-semibold transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400 ${
                locale === "en"
                  ? "bg-sky-400 text-slate-950"
                  : "text-slate-200 hover:text-sky-200"
              }`}
            >
              EN
            </button>
            <button
              type="button"
              onClick={() => onLocaleChange("te")}
              aria-pressed={locale === "te"}
              className={`rounded-md px-2.5 py-1 text-xs font-semibold transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400 ${
                locale === "te"
                  ? "bg-amber-300 text-slate-950"
                  : "text-slate-200 hover:text-amber-200"
              }`}
            >
              తెలుగు
            </button>
          </div>
        </div>
      </div>
    </header>
  );
}
