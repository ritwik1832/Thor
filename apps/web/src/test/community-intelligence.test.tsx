import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { TrendChart } from "@/components/community/trend-chart";
import type { TrendComparison } from "@/lib/api/community";
import CommunityIntelligencePage from "@/app/thor/community-intelligence/page";
import { en } from "@/lib/i18n/en";

vi.mock("@/lib/auth/auth-context", () => ({
  useAuth: () => ({
    status: "unauthenticated",
    role: null,
    accessToken: null,
    signOut: vi.fn(),
  }),
}));

vi.mock("@/lib/i18n/locale-context", () => ({
  useLocale: () => ({
    locale: "en",
    setLocale: vi.fn(),
    t: en,
  }),
}));

vi.mock("next/navigation", () => ({
  usePathname: () => "/thor/community-intelligence",
}));

describe("Community Intelligence Dashboard & TrendChart", () => {
  it("renders daily complaint series and category distribution without fake rates", () => {
    const sample: TrendComparison = {
      dataset: "demo",
      is_simulated: true,
      window_days: 7,
      current_count: 14,
      previous_count: 9,
      delta_count: 5,
      percent_change: 55.6,
      trend_direction: "increasing",
      observation_count: 23,
      completeness_note: "Population-level incidence rates omitted without verified denominators.",
      series_daily: [
        { bucket_label: "Dec 28", period_start: "2026-12-28T00:00:00Z", count: 4, category_counts: {} },
        { bucket_label: "Dec 29", period_start: "2026-12-29T00:00:00Z", count: 10, category_counts: {} },
      ],
      series_weekly: [
        { bucket_label: "W1", period_start: "2026-12-22T00:00:00Z", count: 9, category_counts: {} },
      ],
      series_monthly: [
        { bucket_label: "M1", period_start: "2026-11-29T00:00:00Z", count: 23, category_counts: {} },
      ],
      category_distribution: { drainage: 7, garbage: 6 },
      recurring_issues: [],
      persistent_unresolved_count: 1,
    };
    render(<TrendChart trends={sample} />);
    expect(screen.getByText(/Complaint Volume/i)).toBeInTheDocument();
    expect(screen.getByText(/Category Distribution/i)).toBeInTheDocument();
    expect(screen.getByText(/drainage/i)).toBeInTheDocument();
    expect(screen.getByText(/verified denominators/i)).toBeInTheDocument();
  });

  it("protects /thor/community-intelligence behind RoleGuard when unauthenticated", () => {
    render(<CommunityIntelligencePage />);
    expect(screen.getByText(en.common.accessDeniedTitle)).toBeInTheDocument();
  });
});
