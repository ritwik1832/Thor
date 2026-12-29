"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  FilePlus2,
  Globe,
  Home,
  LayoutDashboard,
  ListChecks,
  LogIn,
  LogOut,
  MapPin,
  Phone,
  Shield,
  Sparkles,
} from "lucide-react";
import { BrandEmblem } from "@/components/layout/brand-emblem";
import { useAuth } from "@/lib/auth/auth-context";
import { SUPPORTED_LOCALES } from "@/lib/i18n/locales";
import { useLocale } from "@/lib/i18n/locale-context";
import { cn } from "@/lib/utils";

export function LanguageSwitcher() {
  const { locale, setLocale, t } = useLocale();

  return (
    <div
      role="group"
      aria-label={t.nav.languageLabel}
      className="inline-flex items-center rounded-lg border border-[#36C5F0]/35 bg-[#101D30] p-0.5"
    >
      <Globe className="mx-1.5 h-3.5 w-3.5 text-[#36C5F0]" aria-hidden="true" />
      {SUPPORTED_LOCALES.map((item) => {
        const active = locale === item.code;
        return (
          <button
            key={item.code}
            type="button"
            onClick={() => setLocale(item.code)}
            aria-pressed={active}
            className={cn(
              "min-h-8 rounded-md px-2.5 py-1 text-xs font-semibold transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#36C5F0]",
              active
                ? item.code === "te"
                  ? "bg-[#E6B85C] text-[#07111F]"
                  : "bg-[#36C5F0] text-[#07111F]"
                : "text-[#F4F7FC] hover:text-[#36C5F0]",
            )}
          >
            {item.nativeLabel}
          </button>
        );
      })}
    </div>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname() ?? "";
  const { t } = useLocale();
  const { status, role, signOut } = useAuth();

  const navItems = [
    { href: "/citizen/home", label: t.nav.citizenHome, icon: Home },
    { href: "/citizen/report", label: t.nav.report, icon: FilePlus2 },
    { href: "/citizen/complaints", label: t.nav.myComplaints, icon: ListChecks },
    { href: "/directory", label: t.nav.directory, icon: Phone },
    { href: "/officer/dashboard", label: t.nav.officerDashboard, icon: LayoutDashboard },
    { href: "/thor/command-center", label: t.nav.commandCenter, icon: Sparkles },
    { href: "/thor/community-intelligence", label: "Community AI", icon: MapPin },
  ];

  return (
    <div className="flex min-h-screen flex-col bg-[#07111F] text-[#F4F7FC]">
      <header className="sticky top-0 z-40 border-b border-[#36C5F0]/20 bg-[#07111F]/90 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3 sm:px-6 lg:px-8">
          <Link
            href="/"
            className="flex items-center gap-2.5 rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#36C5F0]"
          >
            <BrandEmblem className="h-9 w-9" />
            <div className="leading-tight">
              <span className="block font-[family-name:var(--font-display)] text-base font-bold tracking-wide text-[#F4F7FC]">
                {t.brand.title} <span className="text-[#E6B85C]">{t.brand.accent}</span>
              </span>
              <span className="hidden text-[10px] font-medium tracking-wider text-[#36C5F0] uppercase sm:block">
                {t.brand.subtitle}
              </span>
            </div>
          </Link>

          <nav aria-label="Workspace navigation" className="hidden items-center gap-1 lg:flex">
            {navItems.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn(
                    "inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-xs font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#36C5F0]",
                    active
                      ? "bg-[#14243A] text-[#36C5F0] border border-[#36C5F0]/35"
                      : "text-[#A9B8CC] hover:bg-[#101D30] hover:text-[#F4F7FC]",
                  )}
                >
                  <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </nav>

          <div className="flex items-center gap-2">
            <LanguageSwitcher />
            {status === "authenticated" ? (
              <button
                type="button"
                onClick={() => void signOut()}
                className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-[#E6B85C]/40 bg-[#101D30] px-3 py-1.5 text-xs font-semibold text-[#E6B85C] hover:bg-[#E6B85C]/15 cursor-pointer"
              >
                <Shield className="h-3.5 w-3.5 hidden sm:inline" aria-hidden="true" />
                <span className="hidden sm:inline uppercase">{role}</span>
                <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
                <span className="sr-only sm:not-sr-only">{t.nav.signOut}</span>
              </button>
            ) : (
              <Link
                href="/login"
                className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-[#36C5F0]/40 bg-[#101D30] px-3 py-1.5 text-xs font-semibold text-[#F4F7FC] hover:border-[#36C5F0]"
              >
                <LogIn className="h-3.5 w-3.5 text-[#36C5F0]" aria-hidden="true" />
                <span>{t.nav.signIn}</span>
              </Link>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1 pb-24 lg:pb-12">{children}</main>

      {/* Accessible mobile bottom bar for rural citizen thumb navigation */}
      <nav
        aria-label="Mobile quick navigation"
        className="fixed inset-x-0 bottom-0 z-40 grid grid-cols-4 border-t border-[#36C5F0]/25 bg-[#07111F]/95 px-2 py-2 backdrop-blur-xl lg:hidden"
      >
        {[navItems[0], navItems[1], navItems[2], navItems[3]].map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex min-h-12 flex-col items-center justify-center gap-1 rounded-lg px-1 py-1 text-[10px] font-semibold",
                active ? "text-[#36C5F0] bg-[#14243A]" : "text-[#A9B8CC]",
              )}
            >
              <Icon className="h-5 w-5" aria-hidden="true" />
              <span className="truncate max-w-full">{item.label}</span>
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
