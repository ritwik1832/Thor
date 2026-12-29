import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import DemoControlPage from "@/app/admin/demo-control/page";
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
  usePathname: () => "/admin/demo-control",
}));

describe("Hackathon Demo Control page", () => {
  it("protects /admin/demo-control behind admin RoleGuard", () => {
    render(<DemoControlPage />);
    expect(screen.getByText(en.common.accessDeniedTitle)).toBeInTheDocument();
  });
});
