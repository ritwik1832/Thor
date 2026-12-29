import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import ModelLabPage from "@/app/thor/model-lab/page";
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
  usePathname: () => "/thor/model-lab",
}));

describe("THOR Model Lab page", () => {
  it("protects /thor/model-lab behind admin RoleGuard", () => {
    render(<ModelLabPage />);
    expect(screen.getByText(en.common.accessDeniedTitle)).toBeInTheDocument();
  });
});
