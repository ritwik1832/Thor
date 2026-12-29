import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { RoleGuard } from "@/components/auth/role-guard";
import * as authModule from "@/lib/auth/auth-context";
import { LocaleProvider } from "@/lib/i18n/locale-context";

describe("RoleGuard Route Protection", () => {
  it("blocks unauthenticated users from protected officer routes", () => {
    vi.spyOn(authModule, "useAuth").mockReturnValue({
      status: "unauthenticated",
      accessToken: null,
      profile: null,
      role: null,
      errorMessage: null,
      signIn: async () => undefined,
      signUpCitizen: async () => "",
      signOut: async () => undefined,
      refreshProfile: async () => undefined,
    });

    render(
      <LocaleProvider>
        <RoleGuard allowedRoles={["officer", "admin"]} workspaceName="Officer Dashboard">
          <div>SECRET OFFICER CONTENT</div>
        </RoleGuard>
      </LocaleProvider>,
    );

    expect(screen.queryByText("SECRET OFFICER CONTENT")).not.toBeInTheDocument();
    expect(screen.getByText(/Access Restricted/i)).toBeInTheDocument();
  });

  it("blocks citizen role from accessing THOR Command Centre", () => {
    vi.spyOn(authModule, "useAuth").mockReturnValue({
      status: "authenticated",
      accessToken: "citizen-token",
      profile: {
        id: "11111111-1111-4111-8111-111111111111",
        preferred_language: "en",
        role: "citizen",
        is_active: true,
      },
      role: "citizen",
      errorMessage: null,
      signIn: async () => undefined,
      signUpCitizen: async () => "",
      signOut: async () => undefined,
      refreshProfile: async () => undefined,
    });

    render(
      <LocaleProvider>
        <RoleGuard allowedRoles={["officer", "admin"]} workspaceName="THOR Command Centre">
          <div>PROTECTED THOR CONTENT</div>
        </RoleGuard>
      </LocaleProvider>,
    );

    expect(screen.queryByText("PROTECTED THOR CONTENT")).not.toBeInTheDocument();
    expect(screen.getByText(/Verified role:/i)).toHaveTextContent("citizen");
  });

  it("allows verified officer role to view protected workspace", () => {
    vi.spyOn(authModule, "useAuth").mockReturnValue({
      status: "authenticated",
      accessToken: "officer-token",
      profile: {
        id: "22222222-2222-4222-8222-222222222222",
        preferred_language: "en",
        role: "officer",
        is_active: true,
      },
      role: "officer",
      errorMessage: null,
      signIn: async () => undefined,
      signUpCitizen: async () => "",
      signOut: async () => undefined,
      refreshProfile: async () => undefined,
    });

    render(
      <LocaleProvider>
        <RoleGuard allowedRoles={["officer", "admin"]} workspaceName="Officer Dashboard">
          <div>AUTHORIZED OFFICER WORKSPACE</div>
        </RoleGuard>
      </LocaleProvider>,
    );

    expect(screen.getByText("AUTHORIZED OFFICER WORKSPACE")).toBeInTheDocument();
  });
});
