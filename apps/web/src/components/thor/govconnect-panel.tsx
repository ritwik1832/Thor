"use client";

import { useEffect, useState } from "react";
import { ExternalLink, ShieldCheck } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { publicEnv } from "@/lib/env";

interface GovProvider {
  provider_code: string;
  provider_name: string;
  official_portal_url: string;
  supported_department_codes: number[];
  integration_mode: "official_api" | "assisted_portal" | "sandbox";
  readiness_status: string;
  submission_available: boolean;
  status_lookup_available: boolean;
  webhook_available: boolean;
  notes?: string | null;
}

function readinessBadge(status: string, code: string) {
  if (status === "connected") return { variant: "success" as const, label: "CONNECTED" };
  if (code.startsWith("mock_")) return { variant: "gold" as const, label: "MOCK SIMULATOR · DEMO" };
  if (status === "sandbox_only") return { variant: "gold" as const, label: "SANDBOX DEMO" };
  if (status === "assisted_only") return { variant: "electric" as const, label: "AWAITING CITIZEN ACTION" };
  return { variant: "neutral" as const, label: "NOT CONFIGURED" };
}

export function GovConnectPanel() {
  const [providers, setProviders] = useState<GovProvider[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetch(`${publicEnv.apiUrl}/api/v1/govconnect/providers`, { signal: controller.signal })
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(`HTTP ${res.status}`))))
      .then((rows: GovProvider[]) => setProviders(rows))
      .catch(() => setError("GOVCONNECT provider registry is offline (start FastAPI on :8000)."));
    return () => controller.abort();
  }, []);

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="flex items-center gap-2 font-[family-name:var(--font-display)] text-2xl font-bold text-[#F4F7FC]">
          <ShieldCheck className="h-6 w-6 text-[#E6B85C]" aria-hidden="true" />
          <span>GOVCONNECT 360 — Government Integration Gateway</span>
        </h2>
        <Badge variant="gold">No Official API Connected Yet</Badge>
      </div>

      {error && (
        <p className="rounded-xl border border-[#E6B85C]/35 bg-[#E6B85C]/10 px-4 py-3 text-xs text-[#F4F7FC]">
          {error}
        </p>
      )}

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {providers.map((p) => {
          const badge = readinessBadge(p.readiness_status, p.provider_code);
          return (
            <Card key={p.provider_code} className="bg-[#14243A] space-y-3">
              <div className="flex items-start justify-between gap-2">
                <h3 className="font-[family-name:var(--font-display)] text-base font-bold text-[#F4F7FC]">
                  {p.provider_name}
                </h3>
                <Badge variant={badge.variant} className="shrink-0 text-[10px]">
                  {badge.label}
                </Badge>
              </div>
              <p className="text-xs leading-relaxed text-[#A9B8CC]">{p.notes}</p>
              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#36C5F0]/15 pt-3 text-[11px] text-[#A9B8CC]">
                <span>Depts: {p.supported_department_codes.join(", ")}</span>
                {p.integration_mode !== "sandbox" && (
                  <a
                    href={p.official_portal_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 font-semibold text-[#36C5F0] hover:underline"
                  >
                    <span>Official Portal</span>
                    <ExternalLink className="h-3 w-3" aria-hidden="true" />
                  </a>
                )}
              </div>
            </Card>
          );
        })}
      </div>
    </section>
  );
}
