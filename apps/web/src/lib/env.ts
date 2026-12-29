/**
 * Public frontend environment configuration.
 * Only NEXT_PUBLIC_* variables may ever be accessed here.
 * Private keys (Gemini, Sarvam AI, Supabase service role, DB URL) stay strictly in apps/api.
 */
const rawSupabaseUrl = (process.env.NEXT_PUBLIC_SUPABASE_URL || "").trim().replace(/\/+$/, "");
const rawSupabasePublishableKey = (
  process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY || ""
).trim();

export const publicEnv = {
  appName: process.env.NEXT_PUBLIC_APP_NAME || "PRAJAVOICE 360",
  apiUrl: (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/+$/, ""),
  supabaseUrl: rawSupabaseUrl,
  supabasePublishableKey: rawSupabasePublishableKey,
  isSupabaseConfigured: Boolean(rawSupabaseUrl && rawSupabasePublishableKey),
} as const;
