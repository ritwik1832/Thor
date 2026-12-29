import { describe, expect, it } from "vitest";
import { classifyVoiceIntent, routeVoiceCommand } from "@/lib/voice/voice-command-router";

describe("Allowlisted Voice Command Router (Regression Suite)", () => {
  it("routes English navigation & tracking commands accurately", () => {
    expect(routeVoiceCommand("Open my complaints.")).toMatchObject({
      matched: true,
      commandId: "open_complaints",
      intentClass: "navigation_command",
      action: { type: "navigate", path: "/citizen/complaints" },
      confirmEn: "Opening your complaints.",
    });
    expect(routeVoiceCommand("Report a problem.")).toMatchObject({
      matched: true,
      commandId: "report_issue",
      action: { type: "navigate", path: "/citizen/report" },
    });
    expect(routeVoiceCommand("Track my complaint.")).toMatchObject({
      matched: true,
      commandId: "track_complaint",
      intentClass: "tracking_request",
      action: { type: "navigate", path: "/citizen/complaints" },
    });
    expect(routeVoiceCommand("Show my complaint status.")).toMatchObject({
      matched: true,
      commandId: "track_complaint",
      intentClass: "tracking_request",
    });
    expect(routeVoiceCommand("open home")).toMatchObject({
      matched: true,
      commandId: "open_home",
    });
    expect(routeVoiceCommand("go back")).toMatchObject({
      matched: true,
      commandId: "go_back",
      action: { type: "go_back" },
    });
    expect(routeVoiceCommand("Change language to Telugu.")).toMatchObject({
      matched: true,
      commandId: "switch_to_telugu",
      action: { type: "set_locale", locale: "te" },
    });
    expect(routeVoiceCommand("show pending complaints")).toMatchObject({
      matched: true,
      commandId: "show_pending_complaints",
      requiresOfficerRole: true,
      action: { type: "navigate", path: "/officer/complaints?status=submitted" },
    });
    expect(routeVoiceCommand("open officer dashboard")).toMatchObject({
      matched: true,
      commandId: "open_officer_dashboard",
      requiresOfficerRole: true,
    });
    expect(routeVoiceCommand("Show departments.")).toMatchObject({
      matched: true,
      commandId: "show_departments",
      action: { type: "navigate", path: "/directory" },
    });
    expect(routeVoiceCommand("Check complaint status.")).toMatchObject({
      matched: true,
      commandId: "track_complaint",
      intentClass: "tracking_request",
    });
    expect(routeVoiceCommand("Report a drainage problem.")).toMatchObject({
      matched: false,
      intentClass: "complaint_description",
    });
  });

  it("routes ALL requested Telugu and code-mixed commands accurately", () => {
    expect(routeVoiceCommand("నా ఫిర్యాదులు చూపించు.")).toMatchObject({
      matched: true,
      commandId: "open_complaints",
      action: { type: "navigate", path: "/citizen/complaints" },
    });
    expect(routeVoiceCommand("ఫిర్యాదు నమోదు చేయి.")).toMatchObject({
      matched: true,
      commandId: "report_issue",
      action: { type: "navigate", path: "/citizen/report" },
    });
    // Previously hijacked by `report_issue` because of bare "ఫిర్యాదు"!
    expect(routeVoiceCommand("నా ఫిర్యాదు పరిస్థితి చెప్పు.")).toMatchObject({
      matched: true,
      commandId: "track_complaint",
      intentClass: "tracking_request",
      action: { type: "navigate", path: "/citizen/complaints" },
    });
    expect(routeVoiceCommand("హోమ్ పేజీకి వెళ్ళు.")).toMatchObject({
      matched: true,
      commandId: "open_home",
      action: { type: "navigate", path: "/citizen/home" },
    });
    expect(routeVoiceCommand("వెనక్కి వెళ్ళు.")).toMatchObject({
      matched: true,
      commandId: "go_back",
      action: { type: "go_back" },
    });
    expect(routeVoiceCommand("సహాయం కావాలి.")).toMatchObject({
      matched: true,
      commandId: "help",
      action: { type: "help" },
    });
    expect(routeVoiceCommand("భాష మార్చు.")).toMatchObject({
      matched: true,
      commandId: "toggle_language",
      action: { type: "toggle_locale" },
    });
    expect(routeVoiceCommand("తెలుగు లో మాట్లాడు.")).toMatchObject({
      matched: true,
      commandId: "switch_to_telugu",
      action: { type: "set_locale", locale: "te" },
    });
    expect(routeVoiceCommand("ఇంగ్లీష్ లో మాట్లాడు.")).toMatchObject({
      matched: true,
      commandId: "switch_to_english",
      action: { type: "set_locale", locale: "en" },
    });
    expect(routeVoiceCommand("complaint status cheppu")).toMatchObject({
      matched: true,
      commandId: "track_complaint",
    });
    expect(routeVoiceCommand("శాఖలను చూపించు.")).toMatchObject({
      matched: true,
      commandId: "show_departments",
      action: { type: "navigate", path: "/directory" },
    });
    expect(routeVoiceCommand("నా ఫిర్యాదు స్థితి చెప్పు.")).toMatchObject({
      matched: true,
      commandId: "track_complaint",
      intentClass: "tracking_request",
    });
  });

  it("NEVER hijacks civic complaint descriptions as navigation commands", () => {
    expect(routeVoiceCommand("Our village has a drainage problem near my home")).toMatchObject({
      matched: false,
      intentClass: "complaint_description",
    });
    expect(routeVoiceCommand("మా గ్రామంలో డ్రైనేజ్ సమస్య ఉంది.")).toMatchObject({
      matched: false,
      intentClass: "complaint_description",
    });
    expect(classifyVoiceIntent("Garbage has not been collected back of the school")).toBe(
      "complaint_description",
    );
    expect(classifyVoiceIntent("How do I report garbage collection issues?")).toBe(
      "knowledge_question",
    );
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
