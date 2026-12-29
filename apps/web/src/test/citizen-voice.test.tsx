import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { VoiceAssistant } from "@/components/voice/VoiceAssistant";
import { LocaleProvider } from "@/lib/i18n/locale-context";

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: vi.fn(),
    back: vi.fn(),
  }),
}));

describe("VoiceAssistant Component", () => {
  it("honestly displays unavailable state when backend STT is not reachable/configured", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValueOnce(new Error("offline"));

    render(
      <LocaleProvider>
        <VoiceAssistant />
      </LocaleProvider>,
    );

    await waitFor(() => {
      expect(screen.getByTestId("voice-status")).toHaveTextContent(
        /Voice service unavailable/i,
      );
    });
    fireEvent.click(screen.getByRole("button", { name: /Voice microphone control/i }));
    expect(screen.getByTestId("voice-feedback")).toHaveTextContent(/Phase 4/i);
  });

  it("executes typed allowlisted help command and rejects unsafe input", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValueOnce(new Error("offline"));

    render(
      <LocaleProvider>
        <VoiceAssistant />
      </LocaleProvider>,
    );

    const input = screen.getByRole("textbox");
    fireEvent.change(input, { target: { value: "help" } });
    fireEvent.click(screen.getByRole("button", { name: /Run/i }));
    expect(screen.getByTestId("voice-feedback")).toHaveTextContent(/Available commands/i);

    fireEvent.change(input, { target: { value: "javascript:alert(1)" } });
    fireEvent.click(screen.getByRole("button", { name: /Run/i }));
    expect(screen.getByTestId("voice-status")).toHaveTextContent(/Command error/i);
    expect(screen.getByTestId("voice-feedback")).toHaveTextContent(/not in the allowlist/i);
  });
});
