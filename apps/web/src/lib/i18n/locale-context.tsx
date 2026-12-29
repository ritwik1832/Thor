"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { en, type TranslationDict } from "@/lib/i18n/en";
import { te } from "@/lib/i18n/te";
import { DEFAULT_LOCALE, type Locale } from "@/lib/i18n/locales";

const STORAGE_KEY = "pv360_locale";

const DICTIONARIES: Record<Locale, TranslationDict> = {
  en,
  te,
};

interface LocaleContextValue {
  locale: Locale;
  setLocale: (next: Locale) => void;
  t: TranslationDict;
}

const LocaleContext = createContext<LocaleContextValue | null>(null);

export function LocaleProvider({ children }: { children: React.ReactNode }) {
  const [locale, setLocaleState] = useState<Locale>(DEFAULT_LOCALE);

  useEffect(() => {
    let saved: string | null = null;
    try {
      saved = window.localStorage.getItem(STORAGE_KEY);
    } catch {
      saved = null;
    }
    if (saved === "en" || saved === "te") {
      document.documentElement.lang = saved;
      const id = window.setTimeout(() => setLocaleState(saved as Locale), 0);
      return () => window.clearTimeout(id);
    }
  }, []);

  const setLocale = useCallback((next: Locale) => {
    setLocaleState(next);
    document.documentElement.lang = next;
    try {
      window.localStorage.setItem(STORAGE_KEY, next);
    } catch {
      // Non-fatal
    }
  }, []);

  return (
    <LocaleContext.Provider value={{ locale, setLocale, t: DICTIONARIES[locale] }}>
      {children}
    </LocaleContext.Provider>
  );
}

export function useLocale(): LocaleContextValue {
  const ctx = useContext(LocaleContext);
  if (!ctx) {
    return { locale: DEFAULT_LOCALE, setLocale: () => undefined, t: DICTIONARIES[DEFAULT_LOCALE] };
  }
  return ctx;
}
