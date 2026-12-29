"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "@/lib/api/endpoints";
import type { Profile, UserRole } from "@/lib/api/types";
import { supabaseAuth } from "@/lib/auth/supabase-auth";
import { publicEnv } from "@/lib/env";

const SESSION_KEY = "pv360_access_token";

export type AuthStatus =
  | "loading"
  | "unconfigured"
  | "unauthenticated"
  | "authenticated"
  | "error";

interface AuthContextValue {
  status: AuthStatus;
  accessToken: string | null;
  profile: Profile | null;
  role: UserRole | null;
  errorMessage: string | null;
  signIn: (email: string, password: string) => Promise<void>;
  signUpCitizen: (email: string, password: string, fullName?: string) => Promise<string>;
  signOut: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

/**
 * Provides authentication state with BACKEND-VERIFIED roles only.
 * Never reads or trusts role claims from client-editable user_metadata or URL params.
 */
export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>(
    publicEnv.isSupabaseConfigured ? "loading" : "unconfigured",
  );
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const loadVerifiedProfile = useCallback(async (token: string) => {
    try {
      const verifiedProfile = await api.getMyProfile(token);
      setAccessToken(token);
      setProfile(verifiedProfile);
      setErrorMessage(null);
      setStatus("authenticated");
    } catch (err) {
      setAccessToken(null);
      setProfile(null);
      try {
        window.sessionStorage.removeItem(SESSION_KEY);
      } catch {
        // Ignore storage errors
      }
      setErrorMessage(err instanceof Error ? err.message : "Could not verify session.");
      setStatus("unauthenticated");
    }
  }, []);

  useEffect(() => {
    if (!publicEnv.isSupabaseConfigured) {
      return;
    }
    let storedToken: string | null = null;
    try {
      storedToken = window.sessionStorage.getItem(SESSION_KEY);
    } catch {
      storedToken = null;
    }
    if (!storedToken) {
      const id = window.setTimeout(() => setStatus("unauthenticated"), 0);
      return () => window.clearTimeout(id);
    }
    const id = window.setTimeout(() => {
      void loadVerifiedProfile(storedToken!);
    }, 0);
    return () => window.clearTimeout(id);
  }, [loadVerifiedProfile]);

  const signIn = useCallback(
    async (email: string, password: string) => {
      setErrorMessage(null);
      setStatus("loading");
      try {
        const session = await supabaseAuth.signInWithPassword(email, password);
        try {
          window.sessionStorage.setItem(SESSION_KEY, session.access_token);
        } catch {
          // Non-fatal
        }
        await loadVerifiedProfile(session.access_token);
      } catch (err) {
        setStatus("unauthenticated");
        const message = err instanceof Error ? err.message : "Sign in failed.";
        setErrorMessage(message);
        throw err;
      }
    },
    [loadVerifiedProfile],
  );

  const signUpCitizen = useCallback(async (email: string, password: string, fullName?: string) => {
    setErrorMessage(null);
    return supabaseAuth.signUpCitizen(email, password, fullName);
  }, []);

  const signOut = useCallback(async () => {
    if (accessToken) {
      await supabaseAuth.signOut(accessToken);
    }
    setAccessToken(null);
    setProfile(null);
    setErrorMessage(null);
    try {
      window.sessionStorage.removeItem(SESSION_KEY);
    } catch {
      // Ignore
    }
    setStatus(publicEnv.isSupabaseConfigured ? "unauthenticated" : "unconfigured");
  }, [accessToken]);

  const refreshProfile = useCallback(async () => {
    if (accessToken) {
      await loadVerifiedProfile(accessToken);
    }
  }, [accessToken, loadVerifiedProfile]);

  return (
    <AuthContext.Provider
      value={{
        status,
        accessToken,
        profile,
        role: profile?.role ?? null,
        errorMessage,
        signIn,
        signUpCitizen,
        signOut,
        refreshProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    return {
      status: "unconfigured",
      accessToken: null,
      profile: null,
      role: null,
      errorMessage: null,
      signIn: async () => {
        throw new Error("AuthProvider missing");
      },
      signUpCitizen: async () => {
        throw new Error("AuthProvider missing");
      },
      signOut: async () => undefined,
      refreshProfile: async () => undefined,
    };
  }
  return ctx;
}
