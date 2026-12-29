"use client";

import { useState } from "react";
import { Footer } from "@/components/layout/footer";
import { Navbar } from "@/components/layout/navbar";
import { ArchitectureSection } from "@/components/landing/architecture-section";
import { CapabilitiesSection } from "@/components/landing/capabilities-section";
import { GovernanceSection } from "@/components/landing/governance-section";
import { HeroSection } from "@/components/landing/hero-section";
import { PillarsSection } from "@/components/landing/pillars-section";
import { LANDING_COPY, type SupportedLocale } from "@/lib/content";

export function LandingShell() {
  const [locale, setLocale] = useState<SupportedLocale>("en");
  const copy = LANDING_COPY[locale];

  return (
    <div className="flex min-h-screen flex-col bg-[#040916]" lang={locale}>
      <Navbar copy={copy.nav} locale={locale} onLocaleChange={setLocale} />
      <main className="flex-1">
        <HeroSection copy={copy.hero} />
        <PillarsSection copy={copy.pillars} />
        <CapabilitiesSection copy={copy.capabilities} />
        <ArchitectureSection copy={copy.architecture} />
        <GovernanceSection copy={copy.governance} />
      </main>
      <Footer copy={copy.footer} />
    </div>
  );
}
