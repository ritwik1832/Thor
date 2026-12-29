"use client";

import { useEffect, useState } from "react";
import { Activity, AlertCircle, Loader2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { publicEnv } from "@/lib/env";

type ApiStatus =
  | { state: "checking" }
  | { state: "online"; version: string; phase: string }
  | { state: "offline" };

interface HealthPayload {
  status?: string;
  version?: string;
  phase?: string;
}

/**
 * Honestly checks the live FastAPI /api/v1/health endpoint.
 * Never fabricates an "online" response when the backend is stopped.
 */
export function SystemStatusPill() {
  const [apiStatus, setApiStatus] = useState<ApiStatus>({ state: "checking" });

  useEffect(() => {
    let isActive = true;
    const controller = new AbortController();
    const timeoutId = window.setTimeout(() => controller.abort(), 3500);

    async function checkHealth() {
      try {
        const res = await fetch(`${publicEnv.apiUrl}/api/v1/health`, {
          signal: controller.signal,
          headers: { Accept: "application/json" },
        });
        if (!isActive) return;
        if (!res.ok) {
          setApiStatus({ state: "offline" });
          return;
        }
        const data = (await res.json()) as HealthPayload;
        if (!isActive) return;
        if (data.status === "ok") {
          setApiStatus({
            state: "online",
            version: data.version ?? "0.1.0",
            phase: data.phase ?? "phase-1-foundation",
          });
        } else {
          setApiStatus({ state: "offline" });
        }
      } catch {
        if (isActive) {
          setApiStatus({ state: "offline" });
        }
      } finally {
        window.clearTimeout(timeoutId);
      }
    }

    void checkHealth();

    return () => {
      isActive = false;
      window.clearTimeout(timeoutId);
      controller.abort();
    };
  }, []);

  if (apiStatus.state === "checking") {
    return (
      <Badge variant="neutral" aria-live="polite" data-testid="api-status-pill">
        <Loader2 className="h-3.5 w-3.5 animate-spin text-sky-300" aria-hidden="true" />
        <span>Checking Backend API…</span>
      </Badge>
    );
  }

  if (apiStatus.state === "online") {
    return (
      <Badge variant="success" aria-live="polite" data-testid="api-status-pill">
        <Activity className="h-3.5 w-3.5" aria-hidden="true" />
        <span>
          API Online · v{apiStatus.version} ({apiStatus.phase})
        </span>
      </Badge>
    );
  }

  return (
    <Badge variant="offline" aria-live="polite" data-testid="api-status-pill">
      <AlertCircle className="h-3.5 w-3.5" aria-hidden="true" />
      <span>API Offline · Start FastAPI on :8000</span>
    </Badge>
  );
}
