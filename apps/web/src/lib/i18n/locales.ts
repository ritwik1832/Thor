export type Locale = "en" | "te";

export interface LocaleMeta {
  code: Locale;
  label: string;
  nativeLabel: string;
  dir: "ltr" | "rtl";
}

/**
 * Extensible language registry — add new Indian languages (e.g., hi, ta, kn)
 * by registering metadata here and adding a dictionary in src/lib/i18n/.
 */
export const SUPPORTED_LOCALES: readonly LocaleMeta[] = [
  { code: "en", label: "English", nativeLabel: "EN", dir: "ltr" },
  { code: "te", label: "Telugu", nativeLabel: "తెలుగు", dir: "ltr" },
] as const;

export const DEFAULT_LOCALE: Locale = "en";
