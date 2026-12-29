"use client";

import { Card } from "@/components/ui/card";

export interface DistributionBar {
  label: string;
  count: number;
  tone?: "cyan" | "gold";
}

export function DistributionChart({
  title,
  bars,
  emptyLabel = "No data yet.",
}: {
  title: string;
  bars: DistributionBar[];
  emptyLabel?: string;
}) {
  const max = Math.max(1, ...bars.map((b) => b.count));

  return (
    <Card className="bg-[#14243A]">
      <h2 className="mb-4 font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
        {title}
      </h2>
      {bars.length === 0 ? (
        <p className="text-sm text-[#A9B8CC]">{emptyLabel}</p>
      ) : (
        <div className="space-y-3">
          {bars.map((bar) => (
            <div key={bar.label} className="space-y-1">
              <div className="flex items-center justify-between text-xs font-medium">
                <span className="text-[#F4F7FC]">{bar.label}</span>
                <span className="font-mono text-[#36C5F0]">{bar.count}</span>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#07111F]">
                <div
                  className={`h-full rounded-full transition-all duration-300 ${
                    bar.tone === "gold"
                      ? "bg-gradient-to-r from-[#D4A142] to-[#E6B85C]"
                      : "bg-gradient-to-r from-[#1E88C7] to-[#36C5F0]"
                  }`}
                  style={{ width: `${Math.max(4, Math.round((bar.count / max) * 100))}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}
