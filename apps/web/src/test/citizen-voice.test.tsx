import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { VoiceAssistant } from "@/components/voice/VoiceAssistant";
import { LocaleProvider } from "@/lib/i18n/locale-context";

const pushMock = vi.fn();
const backMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: pushMock,
    back: backMock,
  }),
}));

describe("VoiceAssistant Component (Command Pipeline Regression)", () => {
  beforeEach(() => {
    pushMock.mockReset();
    backMock.mockReset();
  });

  it("honestly displays unavailable state when backend STT is not reachable/configured", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValueOnce(new Error("offline"));

    render(
      <LocaleProvider>
        <VoiceAssistant />
      </LocaleProvider>,
    );

    await waitFor(() => {
      expect(screen.getByTestId("voice-status")).toHaveTextContent(/Voice service unavailable/i);
    });
    fireEvent.click(screen.getByRole("button", { name: /Voice microphone control/i }));
    expect(screen.getByTestId("voice-feedback")).toHaveTextContent(/Phase 4/i);
  });

  it("executes English & Telugu navigation commands and blocks unauthorized officer command", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValueOnce(new Error("offline"));

    render(
      <LocaleProvider>
        <VoiceAssistant />
      </LocaleProvider>,
    );

    const input = screen.getByRole("textbox");

    // TEST 1: English "Open my complaints."
    fireEvent.change(input, { target: { value: "Open my complaints." } });
    fireEvent.click(screen.getByRole("button", { name: /Run/i }));
    expect(pushMock).toHaveBeenCalledWith("/citizen/complaints");
    expect(screen.getByTestId("voice-feedback")).toHaveTextContent(/Opening your complaints/i);

    // TEST 4: Telugu "ఫిర్యాదు నమోదు చేయి."
    fireEvent.change(input, { target: { value: "ఫిర్యాదు నమోదు చేయి." } });
    fireEvent.click(screen.getByRole("button", { name: /Run/i }));
    expect(pushMock).toHaveBeenCalledWith("/citizen/report");

    // TEST 5: Telugu civic complaint starts complaint draft (NEVER hijacked as navigation!)
    pushMock.mockClear();
    fireEvent.change(input, { target: { value: "మా గ్రామంలో డ్రైనేజ్ సమస్య ఉంది." } });
    fireEvent.click(screen.getByRole("button", { name: /Run/i }));
    expect(pushMock).not.toHaveBeenCalled();
    expect(screen.getByTestId("voice-status")).toHaveTextContent(/Transcript received|Transcript ready/i);

    // TEST 12: Unauthorized officer command denied for unauthenticated/citizen user
    fireEvent.change(input, { target: { value: "Open officer dashboard" } });
    fireEvent.click(screen.getByRole("button", { name: /Run/i }));
    expect(pushMock).not.toHaveBeenCalled();
    expect(screen.getByTestId("voice-feedback")).toHaveTextContent(/Access denied/i);

    // Unsafe input blocked
    fireEvent.change(input, { target: { value: "javascript:alert(1)" } });
    fireEvent.click(screen.getByRole("button", { name: /Run/i }));
    expect(screen.getByTestId("voice-status")).toHaveTextContent(/Command error/i);
    expect(screen.getByTestId("voice-feedback")).toHaveTextContent(/not in the allowlist/i);
  });
});
