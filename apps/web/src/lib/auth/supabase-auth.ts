import { publicEnv } from "@/lib/env";

export interface SupabaseSession {
  access_token: string;
  refresh_token?: string;
  expires_at?: number;
  user: {
    id: string;
    email?: string;
  };
}

export class AuthClientError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "AuthClientError";
    this.status = status;
  }
}

function authHeaders(): Record<string, string> {
  return {
    apikey: publicEnv.supabasePublishableKey,
    "Content-Type": "application/json",
    Accept: "application/json",
  };
}

function assertConfigured(): void {
  if (!publicEnv.isSupabaseConfigured) {
    throw new AuthClientError(
      "Supabase public credentials are not configured in apps/web/.env.local.",
      503,
    );
  }
}

/**
 * Minimal zero-dependency Supabase Auth REST client.
 * Uses ONLY NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY.
 * Roles are NEVER read from client user_metadata — always verified by FastAPI /profiles/me.
 */
export const supabaseAuth = {
  async signInWithPassword(email: string, password: string): Promise<SupabaseSession> {
    assertConfigured();
    const res = await fetch(`${publicEnv.supabaseUrl}/auth/v1/token?grant_type=password`, {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify({ email, password }),
    });
    const body = await res.json().catch(() => null);
    if (!res.ok) {
      const msg =
        body?.error_description || body?.msg || body?.error || "Invalid email or password.";
      throw new AuthClientError(String(msg), res.status);
    }
    return {
      access_token: String(body.access_token),
      refresh_token: body.refresh_token ? String(body.refresh_token) : undefined,
      expires_at: typeof body.expires_at === "number" ? body.expires_at : undefined,
      user: {
        id: String(body.user?.id ?? ""),
        email: body.user?.email ? String(body.user.email) : undefined,
      },
    };
  },

  async signUpCitizen(email: string, password: string, fullName?: string): Promise<string> {
    assertConfigured();
    const res = await fetch(`${publicEnv.supabaseUrl}/auth/v1/signup`, {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify({
        email,
        password,
        data: fullName ? { full_name: fullName } : undefined,
      }),
    });
    const body = await res.json().catch(() => null);
    if (!res.ok) {
      const msg = body?.error_description || body?.msg || body?.error || "Could not create account.";
      throw new AuthClientError(String(msg), res.status);
    }
    return body?.access_token
      ? "Account created and signed in."
      : "Account created. Please check your email to confirm before signing in.";
  },

  async signOut(accessToken: string): Promise<void> {
    if (!publicEnv.isSupabaseConfigured || !accessToken) return;
    await fetch(`${publicEnv.supabaseUrl}/auth/v1/logout`, {
      method: "POST",
      headers: {
        ...authHeaders(),
        Authorization: `Bearer ${accessToken}`,
      },
    }).catch(() => undefined);
  },
};
