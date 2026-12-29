import type { Locale } from "@/lib/i18n/locales";

export type VoiceState =
  | "idle"
  | "requesting_permission"
  | "connecting"
  | "listening"
  | "processing"
  | "transcript_ready"
  | "speaking"
  | "completed"
  | "response_ready"
  | "permission_denied"
  | "connection_error"
  | "quota_unavailable"
  | "error"
  | "unavailable";

export type VoiceInputLanguage = "auto" | "te-IN" | "en-IN";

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

export interface VoiceStatusPayload {
  stt_configured: boolean;
  tts_configured: boolean;
  stt_model: string;
  stt_stream_type: string;
  stt_mode: string;
  tts_model: string;
  telugu_speaker_configured: boolean;
  english_speaker_configured: boolean;
  target_sample_rate: number;
  chunk_ms: number;
  raw_audio_stored: boolean;
}

export interface VoiceConfirmationPayload {
  language_code: "te-IN" | "en-IN";
  confirmation_text: string;
  transcript: string;
  complaint_registered: boolean;
  ai_analysis_performed: boolean;
}

/**
 * Clean adapter contract for real-time voice integration (Sarvam AI STT/TTS).
 */
export interface VoiceProviderAdapter {
  readonly providerName: string;
  readonly isAvailable: boolean;
  startListening(locale: Locale): Promise<string | null>;
  stopListening(): void;
  speak(text: string, locale: Locale): Promise<void>;
}
