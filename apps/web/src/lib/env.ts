/**
 * Public frontend environment configuration.
 * Only NEXT_PUBLIC_* variables may ever be accessed here.
 * Private keys (Gemini, Sarvam AI, Supabase service role) stay strictly in apps/api.
 */
export const publicEnv = {
  appName: process.env.NEXT_PUBLIC_APP_NAME || "PRAJAVOICE 360",
  apiUrl: (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/+$/, ""),
} as const;
