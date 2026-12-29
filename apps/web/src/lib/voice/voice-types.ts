import type { Locale } from "@/lib/i18n/locales";

export type VoiceState =
  | "idle"
  | "listening"
  | "processing"
  | "response_ready"
  | "error"
  | "unavailable";

export type VoiceCommandId =
  | "open_home"
  | "open_complaints"
  | "report_issue"
  | "track_complaint"
  | "open_officer_dashboard"
  | "show_pending_complaints"
  | "open_command_center"
  | "switch_to_telugu"
  | "switch_to_english"
  | "go_back"
  | "help";

export type VoiceAction =
  | { type: "navigate"; path: string }
  | { type: "set_locale"; locale: Locale }
  | { type: "go_back" }
  | { type: "help" };

export interface VoiceCommandDefinition {
  id: VoiceCommandId;
  /** Allowlisted English & Telugu trigger phrases (case-insensitive, trimmed). */
  phrases: readonly string[];
  action: VoiceAction;
  requiresOfficerRole?: boolean;
}

export type VoiceRouterResult =
  | {
      matched: true;
      commandId: VoiceCommandId;
      action: VoiceAction;
      normalizedInput: string;
    }
  | {
      matched: false;
      reason: "empty" | "unsafe" | "unknown";
      normalizedInput: string;
    };

/**
 * Clean adapter contract for Phase 4 Sarvam AI STT/TTS integration.
 * Implementations MUST never fake speech recognition when unconfigured.
 */
export interface VoiceProviderAdapter {
  readonly providerName: string;
  readonly isAvailable: boolean;
  startListening(locale: Locale): Promise<string | null>;
  stopListening(): void;
  speak(text: string, locale: Locale): Promise<void>;
}
