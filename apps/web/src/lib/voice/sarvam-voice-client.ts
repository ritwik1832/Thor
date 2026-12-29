import { publicEnv } from "@/lib/env";
import { int16ToBase64, TARGET_SAMPLE_RATE, CHUNK_SAMPLE_COUNT } from "@/lib/voice/audio-resample";
import type {
  VoiceConfirmationPayload,
  VoiceInputLanguage,
  VoiceStatusPayload,
} from "@/lib/voice/voice-types";

export const VOICE_DRAFT_STORAGE_KEY = "pv360_voice_draft";

export interface VoiceDraft {
  transcript: string;
  languageCode: "te-IN" | "en-IN" | "auto";
  confirmedAt: string;
}

export function saveVoiceDraft(draft: VoiceDraft): void {
  try {
    window.sessionStorage.setItem(VOICE_DRAFT_STORAGE_KEY, JSON.stringify(draft));
  } catch {
    // Non-fatal
  }
}

export function consumeVoiceDraft(): VoiceDraft | null {
  try {
    const raw = window.sessionStorage.getItem(VOICE_DRAFT_STORAGE_KEY);
    if (!raw) return null;
    window.sessionStorage.removeItem(VOICE_DRAFT_STORAGE_KEY);
    const parsed = JSON.parse(raw) as VoiceDraft;
    return parsed?.transcript ? parsed : null;
  } catch {
    return null;
  }
}

export function buildVoiceWebSocketUrl(apiUrl: string = publicEnv.apiUrl): string {
  const wsBase = apiUrl.replace(/^https:\/\//i, "wss://").replace(/^http:\/\//i, "ws://");
  return `${wsBase.replace(/\/+$/, "")}/api/v1/voice/stream`;
}

export async function fetchVoiceStatus(signal?: AbortSignal): Promise<VoiceStatusPayload> {
  const res = await fetch(`${publicEnv.apiUrl}/api/v1/voice/status`, { signal });
  if (!res.ok) {
    throw new Error(`Voice status check failed (HTTP ${res.status}).`);
  }
  return (await res.json()) as VoiceStatusPayload;
}

export async function requestVoiceConfirmation(
  transcript: string,
  languageCode: VoiceInputLanguage,
): Promise<VoiceConfirmationPayload> {
  const res = await fetch(`${publicEnv.apiUrl}/api/v1/voice/confirm`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ transcript, language_code: languageCode }),
  });
  if (!res.ok) {
    throw new Error("Could not build confirmation prompt.");
  }
  return (await res.json()) as VoiceConfirmationPayload;
}

export interface VoiceConversePayload {
  session_id: string;
  state:
    | "needs_location"
    | "awaiting_consent"
    | "submitted_demo"
    | "cancelled"
    | "status_reported"
    | "knowledge_answered";
  spoken_text: string;
  spoken_language: "te-IN" | "en-IN";
  requires_consent: boolean;
  is_simulated: boolean;
  disclaimer: string;
  extracted_issues: Array<{ category: string; description: string }>;
  responsible_department?: string | null;
  provider_code?: string | null;
  submission_id?: string | null;
  reference_id?: string | null;
  external_status?: string | null;
  follow_up_questions: string[];
  persisted_to_supabase: boolean;
}

export async function converseWithThorVoice(
  accessToken: string,
  body: {
    transcript: string;
    language_code: VoiceInputLanguage;
    session_id?: string | null;
    location_hint?: string | null;
  },
): Promise<VoiceConversePayload> {
  const res = await fetch(`${publicEnv.apiUrl}/api/v1/voice/converse`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const errBody = await res.json().catch(() => null);
    throw new Error(errBody?.detail ? String(errBody.detail) : `HTTP ${res.status}`);
  }
  return (await res.json()) as VoiceConversePayload;
}

export interface VoiceAnalyzePayload {
  title: string;
  description_en: string | null;
  description_te: string | null;
  original_transcript: string;
  original_language: "en" | "te" | "mixed";
  categories: string[];
  issues: Array<{ category: string; description: string; severity_indicator?: string }>;
  detected_location: string | null;
  area_classification: "urban" | "rural" | "unknown";
  severity: "low" | "medium" | "high" | "critical";
  department_code: number;
  department_name: string;
  division_note: string;
  mapping_status: string;
  analysis_source: string;
  needs_citizen_confirmation: boolean;
}

export async function analyzeVoiceComplaint(
  accessToken: string,
  body: {
    transcript: string;
    language_code: VoiceInputLanguage;
    location_hint?: string | null;
    area_hint?: "urban" | "rural" | "unknown";
  },
): Promise<VoiceAnalyzePayload> {
  const res = await fetch(`${publicEnv.apiUrl}/api/v1/voice/analyze`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const errBody = await res.json().catch(() => null);
    throw new Error(errBody?.detail ? String(errBody.detail) : `Analysis failed (HTTP ${res.status}).`);
  }
  return (await res.json()) as VoiceAnalyzePayload;
}

export async function synthesizeVoiceSpeech(
  accessToken: string,
  text: string,
  languageCode: "te-IN" | "en-IN",
  pace = 1.0,
  signal?: AbortSignal,
): Promise<Blob> {
  const res = await fetch(`${publicEnv.apiUrl}/api/v1/voice/speak`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({
      text,
      language_code: languageCode,
      pace,
      speech_sample_rate: 22050,
    }),
    signal,
  });
  if (!res.ok) {
    const errBody = await res.json().catch(() => null);
    const detail = errBody?.detail ? String(errBody.detail) : `TTS failed (HTTP ${res.status}).`;
    throw new Error(detail);
  }
  return res.blob();
}

export interface LiveVoiceSessionCallbacks {
  onState: (
    state:
      | "requesting_permission"
      | "connecting"
      | "listening"
      | "processing"
      | "completed"
      | "permission_denied"
      | "auth_required"
      | "speech_failed"
      | "connection_error"
      | "quota_unavailable"
      | "error",
  ) => void;
  onPartialTranscript: (text: string, languageCode?: string | null) => void;
  onFinalTranscript: (text: string, languageCode?: string | null) => void;
  onLanguageDetected: (languageCode: string) => void;
  onError: (code: string, message: string) => void;
  onDiagnostic?: (patch: {
    micPermission?: "unknown" | "granted" | "denied" | "unsupported";
    micStatus?: "idle" | "active" | "stopped" | "error";
    audioCaptureStatus?: "idle" | "capturing" | "suspended" | "error";
    audioSampleRate?: number | null;
    chunksSent?: number;
    wsStatus?: "closed" | "connecting" | "open" | "error";
    authStatus?: "unauthenticated" | "authenticating" | "authenticated" | "failed";
    sarvamStatus?: "idle" | "ready" | "streaming" | "error";
    lastSafeError?: string | null;
  }) => void;
}

/**
 * Manages one live Browser -> FastAPI -> Sarvam Saaras v4 streaming session.
 * - Uses AudioWorklet for real 48 kHz -> 16 kHz Int16 PCM resampling.
 * - Authenticates via first WebSocket message (never puts JWT in URL).
 * - Always releases microphone tracks and closes sockets on stop/error/unmount.
 */
export class LiveVoiceSession {
  private ws: WebSocket | null = null;
  private audioContext: AudioContext | null = null;
  private mediaStream: MediaStream | null = null;
  private workletNode: AudioWorkletNode | null = null;
  private sourceNode: MediaStreamAudioSourceNode | null = null;
  private active = false;
  private draining = false;
  private intentionalStop = false;
  private drainTimer: ReturnType<typeof setTimeout> | null = null;
  private flushTimer: ReturnType<typeof setTimeout> | null = null;
  private chunksSent = 0;

  async start(
    accessToken: string,
    languageCode: VoiceInputLanguage,
    callbacks: LiveVoiceSessionCallbacks,
  ): Promise<void> {
    if (this.active || this.draining) {
      return;
    }
    this.active = true;
    this.draining = false;
    this.intentionalStop = false;
    this.chunksSent = 0;
    callbacks.onState("requesting_permission");

    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      this.cleanup();
      callbacks.onDiagnostic?.({
        micPermission: "unsupported",
        micStatus: "error",
        lastSafeError: "Microphone capture is not supported in this browser.",
      });
      callbacks.onState("error");
      callbacks.onError("mic_unsupported", "Microphone capture is not supported in this browser.");
      return;
    }

    try {
      this.mediaStream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });
      callbacks.onDiagnostic?.({ micPermission: "granted", micStatus: "active" });
    } catch {
      this.cleanup();
      callbacks.onDiagnostic?.({
        micPermission: "denied",
        micStatus: "error",
        lastSafeError: "Microphone permission was denied.",
      });
      callbacks.onState("permission_denied");
      callbacks.onError(
        "permission_denied",
        "Microphone permission was denied. Please allow mic access or use manual text input.",
      );
      return;
    }

    callbacks.onState("connecting");
    callbacks.onDiagnostic?.({ wsStatus: "connecting", authStatus: "authenticating" });
    const wsUrl = buildVoiceWebSocketUrl();

    try {
      this.ws = new WebSocket(wsUrl);
    } catch {
      this.cleanup();
      callbacks.onDiagnostic?.({
        wsStatus: "error",
        lastSafeError: "Could not open voice WebSocket connection.",
      });
      callbacks.onState("connection_error");
      callbacks.onError("connection_error", "Could not open voice WebSocket connection.");
      return;
    }

    this.ws.onopen = () => {
      callbacks.onDiagnostic?.({ wsStatus: "open" });
      this.ws?.send(
        JSON.stringify({
          event: "authenticate",
          access_token: accessToken,
        }),
      );
    };

    this.ws.onmessage = (event) => {
      if (typeof event.data !== "string") return;
      let msg: Record<string, unknown>;
      try {
        msg = JSON.parse(event.data) as Record<string, unknown>;
      } catch {
        return;
      }

      const type = String(msg.event || "");
      if (type === "authenticated") {
        callbacks.onDiagnostic?.({ authStatus: "authenticated" });
      } else if (type === "ready") {
        callbacks.onDiagnostic?.({ sarvamStatus: "ready" });
        this.ws?.send(
          JSON.stringify({
            event: "start",
            language_code: languageCode,
            sample_rate: TARGET_SAMPLE_RATE,
          }),
        );
      } else if (type === "session_started") {
        callbacks.onDiagnostic?.({ sarvamStatus: "streaming" });
        void this.startAudioPipeline(callbacks);
      } else if (type === "transcript_partial") {
        callbacks.onPartialTranscript(
          String(msg.text || ""),
          msg.language_code ? String(msg.language_code) : null,
        );
      } else if (type === "language_detected" && msg.language_code) {
        callbacks.onLanguageDetected(String(msg.language_code));
      } else if (type === "transcript_final") {
        callbacks.onFinalTranscript(
          String(msg.text || ""),
          msg.language_code ? String(msg.language_code) : null,
        );
      } else if (type === "vad_speech_end") {
        callbacks.onState("processing");
      } else if (type === "session_completed") {
        this.cleanup();
        callbacks.onState("completed");
      } else if (type === "voice_error") {
        const code = String(msg.code || "voice_error");
        const message = String(msg.message || "Voice service error.");
        if (code === "quota_unavailable" || code === "rate_limited") {
          callbacks.onState("quota_unavailable");
        } else if (code === "unauthorized" || code === "forbidden") {
          callbacks.onState("auth_required");
        } else if (
          code === "provider_connection_error" ||
          code === "provider_disconnected" ||
          code === "idle_timeout"
        ) {
          callbacks.onState("connection_error");
        } else if (
          code === "invalid_request" ||
          code === "provider_server_error" ||
          code === "provider_error"
        ) {
          callbacks.onState("speech_failed");
        } else {
          callbacks.onState("error");
        }
        callbacks.onError(code, message);
      }
    };

    this.ws.onerror = () => {
      if (!this.active && !this.draining) return;
      callbacks.onDiagnostic?.({
        wsStatus: "error",
        sarvamStatus: "error",
        lastSafeError: "Voice connection interrupted.",
      });
      callbacks.onState("connection_error");
      callbacks.onError("connection_error", "Voice connection interrupted.");
      this.cleanup();
    };

    this.ws.onclose = (closeEvent) => {
      const wasDraining = this.draining;
      if ((this.active || this.draining) && !this.intentionalStop) {
        const clean = Boolean(closeEvent?.wasClean && closeEvent?.code === 1000);
        callbacks.onDiagnostic?.({
          wsStatus: clean ? "closed" : "error",
          micStatus: "stopped",
          ...(clean
            ? {}
            : { lastSafeError: `Voice socket closed unexpectedly (code ${closeEvent?.code}).` }),
        });
        if (!clean) {
          callbacks.onState("connection_error");
          callbacks.onError(
            "connection_closed",
            "Voice connection was interrupted. Please tap the microphone to reconnect or use text input.",
          );
        }
        this.cleanup();
      } else if (wasDraining) {
        this.cleanup();
        callbacks.onState("completed");
      }
    };
  }

  private async startAudioPipeline(callbacks: LiveVoiceSessionCallbacks): Promise<void> {
    if (!this.mediaStream || !this.ws || !this.active) return;
    try {
      const AudioCtx =
        window.AudioContext ||
        (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      this.audioContext = new AudioCtx();
      // Critical fix: browsers often initialize AudioContext in `suspended` state
      // inside async WebSocket callbacks, silently emitting ZERO PCM chunks!
      if (this.audioContext.state === "suspended") {
        await this.audioContext.resume();
      }
      await this.audioContext.audioWorklet.addModule("/audio/pcm-processor.worklet.js");
      this.sourceNode = this.audioContext.createMediaStreamSource(this.mediaStream);
      this.workletNode = new AudioWorkletNode(this.audioContext, "pcm16-resample-processor", {
        processorOptions: {
          targetSampleRate: TARGET_SAMPLE_RATE,
          chunkSamples: CHUNK_SAMPLE_COUNT,
        },
      });
      this.workletNode.port.onmessage = (evt: MessageEvent<ArrayBuffer>) => {
        if (!this.active || !this.ws || this.ws.readyState !== WebSocket.OPEN) return;
        const b64 = int16ToBase64(evt.data);
        this.ws.send(JSON.stringify({ event: "audio", audio: b64 }));
        this.chunksSent += 1;
        callbacks.onDiagnostic?.({
          audioCaptureStatus: "capturing",
          audioSampleRate: this.audioContext?.sampleRate ?? null,
          chunksSent: this.chunksSent,
        });
      };
      this.sourceNode.connect(this.workletNode);
      callbacks.onDiagnostic?.({
        audioCaptureStatus: this.audioContext.state === "running" ? "capturing" : "suspended",
        audioSampleRate: this.audioContext.sampleRate,
      });
      callbacks.onState("listening");
    } catch {
      this.cleanup();
      callbacks.onDiagnostic?.({
        audioCaptureStatus: "error",
        lastSafeError: "Could not initialize browser audio resampling.",
      });
      callbacks.onState("error");
      callbacks.onError("audio_pipeline_error", "Could not initialize browser audio resampling.");
    }
  }

  stop(): void {
    if (this.draining || !this.active) {
      return;
    }
    this.intentionalStop = true;
    this.active = false;
    this.draining = true;

    // 1. Flush any trailing PCM16 samples (<100ms) from the AudioWorklet BEFORE stopping mic
    if (this.workletNode) {
      try {
        this.workletNode.port.postMessage("flush");
      } catch {
        // Ignore worklet close races
      }
    }

    const sendStopAndDrain = () => {
      this.stopAudioOnly();
      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        try {
          this.ws.send(JSON.stringify({ event: "stop" }));
        } catch {
          this.cleanup();
          return;
        }
        // Keep WebSocket open briefly so backend drains final Sarvam transcript_final!
        this.drainTimer = setTimeout(() => {
          this.cleanup();
        }, 4500);
      } else {
        this.cleanup();
      }
    };

    this.flushTimer = setTimeout(sendStopAndDrain, 60);
  }

  private stopAudioOnly(): void {
    if (this.workletNode) {
      this.workletNode.port.onmessage = null;
      this.workletNode.disconnect();
      this.workletNode = null;
    }
    if (this.sourceNode) {
      this.sourceNode.disconnect();
      this.sourceNode = null;
    }
    if (this.audioContext) {
      void this.audioContext.close().catch(() => undefined);
      this.audioContext = null;
    }
    if (this.mediaStream) {
      for (const track of this.mediaStream.getTracks()) {
        track.stop();
      }
      this.mediaStream = null;
    }
  }

  cleanup(): void {
    this.active = false;
    this.draining = false;
    if (this.flushTimer) {
      clearTimeout(this.flushTimer);
      this.flushTimer = null;
    }
    if (this.drainTimer) {
      clearTimeout(this.drainTimer);
      this.drainTimer = null;
    }
    this.stopAudioOnly();
    if (this.ws) {
      const sock = this.ws;
      this.ws = null;
      sock.onmessage = null;
      sock.onerror = null;
      sock.onclose = null;
      if (sock.readyState === WebSocket.OPEN || sock.readyState === WebSocket.CONNECTING) {
        sock.close();
      }
    }
  }
}
