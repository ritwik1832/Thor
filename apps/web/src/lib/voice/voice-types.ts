import type { Locale } from "@/lib/i18n/locales";

export type VoiceState =
  | "idle"
  | "requesting_permission"
  | "connecting"
  | "listening"
  | "processing"
  | "transcript_ready"
  | "waiting_for_confirmation"
  | "submitting_complaint"
  | "complaint_registered"
  | "executing_command"
  | "command_completed"
  | "speaking"
  | "completed"
  | "response_ready"
  | "permission_denied"
  | "auth_required"
  | "speech_failed"
  | "connection_error"
  | "quota_unavailable"
  | "error"
  | "unavailable";

export type VoiceInputLanguage = "auto" | "te-IN" | "en-IN";

export type VoiceIntentClass =
  | "navigation_command"
  | "tracking_request"
  | "complaint_description"
  | "knowledge_question"
  | "unknown"
  | "unsafe"
  | "empty";

export type VoiceCommandId =
  | "open_home"
  | "open_complaints"
  | "show_departments"
  | "report_issue"
  | "track_complaint"
  | "open_officer_dashboard"
  | "show_pending_complaints"
  | "open_command_center"
  | "switch_to_telugu"
  | "switch_to_english"
  | "toggle_language"
  | "go_back"
  | "help";

export type VoiceAction =
  | { type: "navigate"; path: string }
  | { type: "set_locale"; locale: Locale }
  | { type: "toggle_locale" }
  | { type: "go_back" }
  | { type: "help" };

export interface VoiceCommandDefinition {
  id: VoiceCommandId;
  /** Allowlisted English, Telugu & code-mixed trigger phrases (exact match). */
  phrases: readonly string[];
  /** Multi-word phrases safe for containment matching inside short command utterances. */
  safeSubstrings?: readonly string[];
  action: VoiceAction;
  requiresOfficerRole?: boolean;
  confirmEn?: string;
  confirmTe?: string;
}

export type VoiceRouterResult =
  | {
      matched: true;
      commandId: VoiceCommandId;
      action: VoiceAction;
      intentClass: "navigation_command" | "tracking_request";
      requiresOfficerRole: boolean;
      confirmEn: string;
      confirmTe: string;
      normalizedInput: string;
    }
  | {
      matched: false;
      reason: "empty" | "unsafe" | "unknown";
      intentClass: Exclude<VoiceIntentClass, "navigation_command">;
      normalizedInput: string;
    };

export interface VoiceDiagnosticSnapshot {
  micPermission: "unknown" | "granted" | "denied" | "unsupported";
  micStatus: "idle" | "active" | "stopped" | "error";
  audioCaptureStatus: "idle" | "capturing" | "suspended" | "error";
  audioSampleRate: number | null;
  chunksSent: number;
  wsStatus: "closed" | "connecting" | "open" | "error";
  authStatus: "unauthenticated" | "authenticating" | "authenticated" | "failed";
  sarvamStatus: "idle" | "ready" | "streaming" | "error";
  partialTranscript: string;
  finalTranscript: string;
  detectedLanguage: string | null;
  commandClassification: VoiceIntentClass | null;
  commandResult: string | null;
  ttsStatus: "idle" | "synthesizing" | "ready" | "unavailable" | "error";
  playbackStatus: "idle" | "playing" | "ended" | "failed";
  lastSafeError: string | null;
}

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
