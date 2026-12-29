import { describe, expect, it } from "vitest";
import { routeVoiceCommand } from "@/lib/voice/voice-command-router";

describe("Allowlisted Voice Command Router", () => {
  it("routes English navigation commands accurately", () => {
    expect(routeVoiceCommand("open home")).toMatchObject({
      matched: true,
      commandId: "open_home",
      action: { type: "navigate", path: "/citizen/home" },
    });
    expect(routeVoiceCommand("Report an issue!")).toMatchObject({
      matched: true,
      commandId: "report_issue",
      action: { type: "navigate", path: "/citizen/report" },
    });
    expect(routeVoiceCommand("open my complaints")).toMatchObject({
      matched: true,
      commandId: "open_complaints",
      action: { type: "navigate", path: "/citizen/complaints" },
    });
    expect(routeVoiceCommand("show pending complaints")).toMatchObject({
      matched: true,
      commandId: "show_pending_complaints",
      action: { type: "navigate", path: "/officer/complaints?status=submitted" },
    });
    expect(routeVoiceCommand("open command center")).toMatchObject({
      matched: true,
      commandId: "open_command_center",
      action: { type: "navigate", path: "/thor/command-center" },
    });
  });

  it("routes Telugu commands and language switches", () => {
    expect(routeVoiceCommand("ఫిర్యాదు నమోదు")).toMatchObject({
      matched: true,
      commandId: "report_issue",
      action: { type: "navigate", path: "/citizen/report" },
    });
    expect(routeVoiceCommand("నా ఫిర్యాదులు")).toMatchObject({
      matched: true,
      commandId: "open_complaints",
    });
    expect(routeVoiceCommand("switch to telugu")).toMatchObject({
      matched: true,
      commandId: "switch_to_telugu",
      action: { type: "set_locale", locale: "te" },
    });
    expect(routeVoiceCommand("go back")).toMatchObject({
      matched: true,
      commandId: "go_back",
      action: { type: "go_back" },
    });
  });

  it("rejects empty, unknown, and unsafe script/URL inputs", () => {
    expect(routeVoiceCommand("   ")).toMatchObject({ matched: false, reason: "empty" });
    expect(routeVoiceCommand("do something random")).toMatchObject({
      matched: false,
      reason: "unknown",
    });
    expect(routeVoiceCommand("javascript:alert(1)")).toMatchObject({
      matched: false,
      reason: "unsafe",
    });
    expect(routeVoiceCommand("https://evil.example.com")).toMatchObject({
      matched: false,
      reason: "unsafe",
    });
    expect(routeVoiceCommand("<script>alert(1)</script>")).toMatchObject({
      matched: false,
      reason: "unsafe",
    });
  });
});
