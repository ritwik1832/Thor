import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import VoiceDiagnosticsPage from "@/app/admin/voice-diagnostics/page";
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
  usePathname: () => "/admin/voice-diagnostics",
}));

describe("Voice Diagnostics page", () => {
  it("protects /admin/voice-diagnostics behind admin RoleGuard", () => {
    render(<VoiceDiagnosticsPage />);
    expect(screen.getByText(en.common.accessDeniedTitle)).toBeInTheDocument();
  });
});
