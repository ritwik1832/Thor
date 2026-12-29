import type { VoiceCommandDefinition } from "@/lib/voice/voice-types";

/**
 * Strict allowlisted voice command registry.
 * Only actions defined in this registry can ever be executed by the router.
 * Arbitrary URLs, scripts, or dynamic shell/eval actions are strictly forbidden.
 */
export const VOICE_COMMAND_REGISTRY: readonly VoiceCommandDefinition[] = [
  {
    id: "open_home",
    phrases: [
      "open home",
      "home",
      "citizen home",
      "go home",
      "హోమ్",
      "హోమ్ ఓపెన్",
      "పౌర హోమ్",
    ],
    action: { type: "navigate", path: "/citizen/home" },
  },
  {
    id: "report_issue",
    phrases: [
      "report an issue",
      "report issue",
      "report problem",
      "new complaint",
      "file complaint",
      "ఫిర్యాదు",
      "ఫిర్యాదు నమోదు",
      "సమస్య నమోదు",
      "సమస్య తెలియజేయి",
    ],
    action: { type: "navigate", path: "/citizen/report" },
  },
  {
    id: "open_complaints",
    phrases: [
      "open my complaints",
      "my complaints",
      "show my complaints",
      "complaints",
      "నా ఫిర్యాదులు",
      "ఫిర్యాదులు చూపించు",
    ],
    action: { type: "navigate", path: "/citizen/complaints" },
  },
  {
    id: "track_complaint",
    phrases: [
      "track complaint",
      "track my complaint",
      "complaint status",
      "ఫిర్యాదు ట్రాక్",
      "ఫిర్యాదు స్థితి",
    ],
    action: { type: "navigate", path: "/citizen/complaints" },
  },
  {
    id: "open_officer_dashboard",
    phrases: [
      "open officer dashboard",
      "officer dashboard",
      "officer portal",
      "అధికారి పోర్టల్",
      "అధికారి డ్యాష్‌బోర్డ్",
    ],
    action: { type: "navigate", path: "/officer/dashboard" },
    requiresOfficerRole: true,
  },
  {
    id: "show_pending_complaints",
    phrases: [
      "show pending complaints",
      "pending complaints",
      "పెండింగ్ ఫిర్యాదులు",
    ],
    action: { type: "navigate", path: "/officer/complaints?status=submitted" },
    requiresOfficerRole: true,
  },
  {
    id: "open_command_center",
    phrases: [
      "open command center",
      "command center",
      "command centre",
      "thor command",
      "కమాండ్ సెంటర్",
      "థోర్ కమాండ్",
    ],
    action: { type: "navigate", path: "/thor/command-center" },
    requiresOfficerRole: true,
  },
  {
    id: "switch_to_telugu",
    phrases: [
      "switch to telugu",
      "change language to telugu",
      "change language telugu",
      "telugu",
      "తెలుగు",
      "భాష తెలుగు",
    ],
    action: { type: "set_locale", locale: "te" },
  },
  {
    id: "switch_to_english",
    phrases: [
      "switch to english",
      "change language to english",
      "change language english",
      "change language",
      "english",
      "ఇంగ్లీష్",
      "భాష ఇంగ్లీష్",
    ],
    action: { type: "set_locale", locale: "en" },
  },
  {
    id: "go_back",
    phrases: ["go back", "back", "వెనుకకు", "వెనక్కి"],
    action: { type: "go_back" },
  },
  {
    id: "help",
    phrases: ["help", "commands", "what can i say", "సహాయం", "కమాండ్స్"],
    action: { type: "help" },
  },
] as const;
