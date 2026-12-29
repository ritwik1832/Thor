"use client";

import { useState } from "react";
import type { TrendComparison } from "@/lib/api/community";
import { cn } from "@/lib/utils";

type SeriesTab = "daily" | "weekly" | "monthly";

export function TrendChart({ trends }: { trends: TrendComparison }) {
  const [tab, setTab] = useState<SeriesTab>("daily");

  const series =
    tab === "daily"
      ? trends.series_daily
      : tab === "weekly"
        ? trends.series_weekly
        : trends.series_monthly;

  const maxCount = Math.max(1, ...series.map((p) => p.count));
  const categoryEntries = Object.entries(trends.category_distribution).sort(
    (a, b) => b[1] - a[1],
  );
  const maxCat = Math.max(1, ...categoryEntries.map(([, v]) => v));

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-semibold text-[#F4F7FC]">Complaint Volume</h3>
          <div className="inline-flex rounded-lg border border-[#36C5F0]/30 bg-[#07111F] p-0.5 text-xs">
            {(["daily", "weekly", "monthly"] as const).map((item) => (
              <button
                key={item}
                type="button"
                onClick={() => setTab(item)}
                className={cn(
                  "rounded-md px-2.5 py-1 capitalize font-semibold cursor-pointer",
                  tab === item
                    ? "bg-[#36C5F0] text-[#07111F]"
                    : "text-[#A9B8CC] hover:text-[#F4F7FC]",
                )}
              >
                {item}
              </button>
            ))}
          </div>
        </div>

        <div className="flex h-44 items-end gap-2 rounded-xl border border-[#36C5F0]/20 bg-[#07111F]/65 p-4">
          {series.map((pt) => {
            const pct = Math.round((pt.count / maxCount) * 100);
            return (
              <div key={pt.bucket_label} className="flex flex-1 flex-col items-center gap-1.5">
                <span className="font-mono text-[11px] font-bold text-[#36C5F0]">{pt.count}</span>
                <div className="flex h-28 w-full items-end">
                  <div
                    className="w-full rounded-t-md bg-gradient-to-t from-[#36C5F0]/40 to-[#36C5F0] transition-all"
                    style={{ height: `${Math.max(4, pct)}%` }}
                    role="img"
                    aria-label={`${pt.bucket_label}: ${pt.count} complaints`}
                  />
                </div>
                <span className="truncate text-[10px] text-[#A9B8CC]">{pt.bucket_label}</span>
              </div>
            );
          })}
        </div>
        <p className="text-[11px] leading-relaxed text-[#A9B8CC]">{trends.completeness_note}</p>
      </div>

      <div className="space-y-4">
        <h3 className="text-sm font-semibold text-[#F4F7FC]">
          Category Distribution (current {trends.window_days}d window)
        </h3>
        <div className="space-y-2.5 rounded-xl border border-[#36C5F0]/20 bg-[#07111F]/65 p-4">
          {categoryEntries.length === 0 ? (
            <p className="text-xs text-[#A9B8CC]">No observations in this reporting period.</p>
          ) : (
            categoryEntries.map(([cat, count]) => (
              <div key={cat} className="space-y-1">
                <div className="flex justify-between text-xs">
                  <span className="capitalize text-[#F4F7FC]">{cat.replaceAll("_", " ")}</span>
                  <span className="font-mono font-semibold text-[#E6B85C]">{count}</span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-[#14243A]">
                  <div
                    className="h-full rounded-full bg-[#E6B85C]"
                    style={{ width: `${Math.round((count / maxCat) * 100)}%` }}
                  />
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
