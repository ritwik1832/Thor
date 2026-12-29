"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { CheckCircle2, Info, RotateCcw, Square, Volume2, X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { OptionalPhotoCapture } from "@/components/voice/OptionalPhotoCapture";
import { VoiceButton } from "@/components/voice/VoiceButton";
import { VoiceCommandInput } from "@/components/voice/VoiceCommandInput";
import { VoiceStatus } from "@/components/voice/VoiceStatus";
import { VoiceTranscript } from "@/components/voice/VoiceTranscript";
import { useAuth } from "@/lib/auth/auth-context";
import { useLocale } from "@/lib/i18n/locale-context";
import {
  converseWithThorVoice,
  fetchVoiceStatus,
  LiveVoiceSession,
  requestVoiceConfirmation,
  saveVoiceDraft,
  synthesizeVoiceSpeech,
  type VoiceConversePayload,
} from "@/lib/voice/sarvam-voice-client";
import { defaultVoiceAdapter } from "@/lib/voice/voice-adapter";
import { routeVoiceCommand } from "@/lib/voice/voice-command-router";
import type {
  VoiceInputLanguage,
  VoiceProviderAdapter,
  VoiceState,
  VoiceStatusPayload,
} from "@/lib/voice/voice-types";

interface VoiceAssistantProps {
  adapter?: VoiceProviderAdapter;
  compact?: boolean;
}

export function VoiceAssistant({
  adapter = defaultVoiceAdapter,
  compact = false,
}: VoiceAssistantProps) {
  const router = useRouter();
  const { locale, setLocale, t } = useLocale();
  const { accessToken, role, status: authStatus } = useAuth();

  const sessionRef = useRef<LiveVoiceSession | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const audioUrlRef = useRef<string | null>(null);
  const lastFinalRef = useRef<string>("");
  const utteranceHandledRef = useRef<boolean>(false);
  const latestPartialRef = useRef<string>("");

  const [backendStatus, setBackendStatus] = useState<VoiceStatusPayload | null>(null);
  const [voiceState, setVoiceState] = useState<VoiceState>("unavailable");
  const [inputLang, setInputLang] = useState<VoiceInputLanguage>("auto");
  const [detectedLang, setDetectedLang] = useState<string | null>(null);
  const [partialTranscript, setPartialTranscript] = useState("");
  const [editableTranscript, setEditableTranscript] = useState("");
  const [lastInput, setLastInput] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [ttsPrompt, setTtsPrompt] = useState<string | null>(null);
  const [ttsLang, setTtsLang] = useState<"te-IN" | "en-IN">("en-IN");
  const [hasAudioBlob, setHasAudioBlob] = useState(false);
  const [conversationSessionId, setConversationSessionId] = useState<string | null>(null);
  const [converseReply, setConverseReply] = useState<VoiceConversePayload | null>(null);

  const liveSttAvailable = Boolean(backendStatus?.stt_configured || adapter.isAvailable);
  const isStreaming =
    voiceState === "requesting_permission" ||
    voiceState === "connecting" ||
    voiceState === "listening" ||
    voiceState === "processing";

  useEffect(() => {
    const controller = new AbortController();
    fetchVoiceStatus(controller.signal)
      .then((status) => {
        setBackendStatus(status);
        setVoiceState(status.stt_configured ? "idle" : "unavailable");
      })
      .catch(() => {
        setBackendStatus(null);
        setVoiceState(adapter.isAvailable ? "idle" : "unavailable");
      });

    return () => {
      controller.abort();
      sessionRef.current?.cleanup();
      if (audioRef.current) {
        audioRef.current.pause();
      }
      if (audioUrlRef.current) {
        URL.revokeObjectURL(audioUrlRef.current);
      }
    };
  }, [adapter.isAvailable]);

  function stopAudioPlayback() {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current = null;
    }
  }

  async function playConfirmationAudio(text: string, lang: "te-IN" | "en-IN") {
    if (!accessToken || !backendStatus?.tts_configured) return;
    const speakerReady =
      lang === "te-IN"
        ? backendStatus.telugu_speaker_configured
        : backendStatus.english_speaker_configured;
    if (!speakerReady) {
      setFeedback(
        `Transcript captured. Set ${
          lang === "te-IN" ? "SARVAM_TTS_TELUGU_SPEAKER" : "SARVAM_TTS_ENGLISH_SPEAKER"
        } in apps/api/.env to enable spoken confirmation.`,
      );
      return;
    }

    try {
      stopAudioPlayback();
      setVoiceState("speaking");
      const blob = await synthesizeVoiceSpeech(accessToken, text, lang, 1.0);
      if (audioUrlRef.current) {
        URL.revokeObjectURL(audioUrlRef.current);
      }
      const url = URL.createObjectURL(blob);
      audioUrlRef.current = url;
      setHasAudioBlob(true);
      const audio = new Audio(url);
      audioRef.current = audio;
      audio.onended = () => setVoiceState("transcript_ready");
      audio.onerror = () => setVoiceState("transcript_ready");
      await audio.play();
    } catch (err) {
      setVoiceState("transcript_ready");
      setFeedback(err instanceof Error ? err.message : "Could not play confirmation audio.");
    }
  }

  async function finalizeUtterance(finalText: string, langHint?: string | null) {
    const cleaned = finalText.trim();
    if (!cleaned) return;
    // Prevent duplicate execution if provider emits the same final transcript twice
    if (utteranceHandledRef.current && lastFinalRef.current === cleaned) {
      return;
    }
    utteranceHandledRef.current = true;
    lastFinalRef.current = cleaned;
    latestPartialRef.current = "";

    // 1. Check allowlisted navigation / locale commands first
    const routed = routeVoiceCommand(cleaned);
    if (routed.matched) {
      setVoiceState("executing_command");
      handleCommand(cleaned);
      return;
    }

    // 2. Otherwise preserve full transcript for citizen review (never auto-submit!)
    setPartialTranscript("");
    setEditableTranscript(cleaned);
    setDetectedLang(langHint || detectedLang);
    setVoiceState("transcript_ready");

    const resolvedLang: VoiceInputLanguage =
      langHint === "te-IN" || langHint === "en-IN" ? langHint : inputLang;

    try {
      const confirmData = await requestVoiceConfirmation(cleaned, resolvedLang);
      setTtsPrompt(confirmData.confirmation_text);
      setTtsLang(confirmData.language_code);
      setFeedback(confirmData.confirmation_text);
      await playConfirmationAudio(confirmData.confirmation_text, confirmData.language_code);
    } catch {
      const fallback =
        resolvedLang === "te-IN"
          ? `మీ ఫిర్యాదును నేను ఇలా విన్నాను: ${cleaned}. ఇది సరిగ్గా ఉందా?`
          : `I understood your complaint. Here is what I heard: ${cleaned}. Is this correct?`;
      setTtsPrompt(fallback);
      setTtsLang(resolvedLang === "te-IN" ? "te-IN" : "en-IN");
      setFeedback(fallback);
    }
  }

  async function handleMicClick() {
    if (isStreaming) {
      // Enter processing state while LiveVoiceSession flushes audio & drains final transcript
      setVoiceState("processing");
      sessionRef.current?.stop();
      return;
    }

    if (!liveSttAvailable) {
      setVoiceState("unavailable");
      setLastInput(null);
      setFeedback(t.voice.unavailableNotice);
      return;
    }

    if (authStatus !== "authenticated" || !accessToken) {
      setVoiceState("auth_required");
      setFeedback("Please sign in first to start a protected live voice session.");
      return;
    }

    setFeedback(null);
    setPartialTranscript("");
    setEditableTranscript("");
    setTtsPrompt(null);
    setHasAudioBlob(false);
    lastFinalRef.current = "";
    utteranceHandledRef.current = false;
    latestPartialRef.current = "";

    if (!sessionRef.current) {
      sessionRef.current = new LiveVoiceSession();
    }

    await sessionRef.current.start(accessToken, inputLang, {
      onState: (next) => {
        if (next === "completed" && !utteranceHandledRef.current) {
          const fallbackPartial = latestPartialRef.current.trim();
          if (fallbackPartial) {
            setEditableTranscript(fallbackPartial);
            setPartialTranscript("");
            setVoiceState("transcript_ready");
            setFeedback(
              "Session ended before final transcript — partial speech preserved below for review (command not auto-executed).",
            );
            return;
          }
          setVoiceState("completed");
          setFeedback("No speech detected. Tap the microphone and speak clearly, or type below.");
          return;
        }
        setVoiceState(next);
      },
      onPartialTranscript: (text, lang) => {
        latestPartialRef.current = text;
        setPartialTranscript(text);
        if (lang) setDetectedLang(lang);
      },
      onLanguageDetected: (lang) => setDetectedLang(lang),
      onFinalTranscript: (text, lang) => {
        void finalizeUtterance(text, lang);
      },
      onError: (_code, message) => {
        setFeedback(message);
      },
    });
  }

  function handleStop() {
    setVoiceState("processing");
    sessionRef.current?.stop();
    stopAudioPlayback();
  }

  function handleReplayAudio() {
    if (audioUrlRef.current) {
      stopAudioPlayback();
      const audio = new Audio(audioUrlRef.current);
      audioRef.current = audio;
      setVoiceState("speaking");
      audio.onended = () => setVoiceState("transcript_ready");
      void audio.play().catch(() => setVoiceState("transcript_ready"));
    } else if (ttsPrompt) {
      void playConfirmationAudio(ttsPrompt, ttsLang);
    }
  }

  function handleConfirmDraft() {
    const cleaned = editableTranscript.trim();
    if (!cleaned) return;
    saveVoiceDraft({
      transcript: cleaned,
      languageCode: detectedLang === "te-IN" ? "te-IN" : detectedLang === "en-IN" ? "en-IN" : inputLang,
      confirmedAt: new Date().toISOString(),
    });
    router.push("/citizen/report");
  }

  function handleCancelTranscript() {
    handleStop();
    setPartialTranscript("");
    setEditableTranscript("");
    setTtsPrompt(null);
    setFeedback(null);
    setHasAudioBlob(false);
    setVoiceState(liveSttAvailable ? "idle" : "unavailable");
  }

  async function sendVoiceTurn(text: string) {
    if (!accessToken) {
      setFeedback("Please sign in first to start the voice-first government assistant.");
      return;
    }
    try {
      setVoiceState("processing");
      const reply = await converseWithThorVoice(accessToken, {
        transcript: text,
        language_code: inputLang,
        session_id: conversationSessionId,
      });
      setConversationSessionId(reply.session_id);
      setConverseReply(reply);
      setTtsPrompt(reply.spoken_text);
      setTtsLang(reply.spoken_language);
      setFeedback(reply.spoken_text);
      setVoiceState(reply.state === "submitted_demo" ? "completed" : "transcript_ready");
      await playConfirmationAudio(reply.spoken_text, reply.spoken_language);
    } catch (err) {
      setVoiceState("error");
      setFeedback(err instanceof Error ? err.message : "Could not reach voice assistant.");
    }
  }

  function handleCommand(raw: string) {
    setVoiceState("processing");
    setLastInput(raw);
    const result = routeVoiceCommand(raw);

    if (!result.matched) {
      if (result.intentClass === "complaint_description" || result.intentClass === "knowledge_question") {
        // Never treat a civic problem description as an unknown/invalid command!
        if (authStatus === "authenticated" && accessToken) {
          void sendVoiceTurn(raw);
        } else {
          const isTeText = /[\u0C00-\u0C7F]/.test(raw);
          saveVoiceDraft({
            transcript: raw.trim(),
            languageCode: isTeText ? "te-IN" : "en-IN",
            confirmedAt: new Date().toISOString(),
          });
          setEditableTranscript(raw.trim());
          setVoiceState("transcript_ready");
          setFeedback(
            isTeText
              ? "మీ ఫిర్యాదును నమోదు చేయడానికి సిద్ధంగా ఉంచాము. దయచేసి నిర్ధారించండి."
              : "Prepared your complaint draft. Please review and confirm.",
          );
        }
        return;
      }
      if (authStatus === "authenticated" && accessToken && converseReply?.requires_consent) {
        void sendVoiceTurn(raw);
        return;
      }
      setVoiceState("error");
      setFeedback(t.voice.unknownCommand);
      return;
    }

    // Strict RBAC guard — never allow citizens to navigate to protected officer pages via voice
    if (result.requiresOfficerRole && role !== "officer" && role !== "admin") {
      setVoiceState("error");
      setFeedback(
        locale === "te"
          ? "అనుమతి నిరాకరించబడింది — ఈ కమాండ్ అధికారులకు మాత్రమే."
          : "Access denied — this voice command requires an authorized officer account.",
      );
      return;
    }

    setVoiceState("command_completed");
    const isTe = locale === "te" || /[\u0C00-\u0C7F]/.test(raw);
    const spokenConfirm = isTe ? result.confirmTe : result.confirmEn;
    const spokenLang: "te-IN" | "en-IN" = isTe ? "te-IN" : "en-IN";

    switch (result.action.type) {
      case "navigate":
        setFeedback(`${spokenConfirm} (→ ${result.action.path})`);
        void playConfirmationAudio(spokenConfirm, spokenLang);
        router.push(result.action.path);
        break;
      case "set_locale":
        setLocale(result.action.locale);
        setFeedback(
          result.action.locale === "te"
            ? "భాష తెలుగుకు మార్చబడింది."
            : "Language switched to English.",
        );
        void playConfirmationAudio(
          result.action.locale === "te"
            ? "భాష తెలుగుకు మార్చబడింది."
            : "Language switched to English.",
          result.action.locale === "te" ? "te-IN" : "en-IN",
        );
        break;
      case "toggle_locale": {
        const nextLocale = locale === "te" ? "en" : "te";
        setLocale(nextLocale);
        const msg =
          nextLocale === "te" ? "భాష తెలుగుకు మార్చబడింది." : "Language switched to English.";
        setFeedback(msg);
        void playConfirmationAudio(msg, nextLocale === "te" ? "te-IN" : "en-IN");
        break;
      }
      case "go_back":
        setFeedback(spokenConfirm);
        void playConfirmationAudio(spokenConfirm, spokenLang);
        router.back();
        break;
      case "help":
        setFeedback(t.voice.helpMessage);
        break;
    }
  }

  return (
    <Card
      className={
        compact
          ? "thor-glass flex flex-col items-center gap-4 text-center"
          : "thor-glass thor-gold-border flex flex-col items-center gap-6 p-6 sm:p-10 text-center"
      }
    >
      <div className="space-y-2">
        <VoiceStatus state={voiceState} />
        <h2 className="font-[family-name:var(--font-display)] text-2xl font-bold text-[#F4F7FC] sm:text-3xl">
          {t.voice.panelTitle}
        </h2>
        <p className="mx-auto max-w-xl text-sm leading-relaxed text-[#A9B8CC] sm:text-base">
          {t.voice.panelSubtitle}
        </p>
      </div>

      {/* Speech Language Mode Selector */}
      <div
        role="group"
        aria-label="Speech recognition language"
        className="inline-flex flex-wrap items-center justify-center gap-1.5 rounded-xl border border-[#36C5F0]/25 bg-[#07111F]/80 p-1"
      >
        {(
          [
            { code: "auto", label: "Auto (TE/EN)" },
            { code: "te-IN", label: "తెలుగు" },
            { code: "en-IN", label: "English" },
          ] as const
        ).map((opt) => (
          <button
            key={opt.code}
            type="button"
            onClick={() => setInputLang(opt.code)}
            aria-pressed={inputLang === opt.code}
            className={`min-h-9 rounded-lg px-3.5 text-xs font-semibold transition-colors cursor-pointer ${
              inputLang === opt.code
                ? "bg-[#36C5F0] text-[#07111F]"
                : "text-[#A9B8CC] hover:text-[#F4F7FC]"
            }`}
          >
            {opt.label}
          </button>
        ))}
      </div>

      <div className="flex items-center justify-center gap-4">
        <VoiceButton state={voiceState} label={t.voice.micLabel} onClick={() => void handleMicClick()} />
        {isStreaming && (
          <Button type="button" variant="outline" size="lg" onClick={handleStop} className="border-rose-400/60 text-rose-200 hover:bg-rose-500/20">
            <Square className="h-4 w-4 fill-current" aria-hidden="true" />
            <span>STOP</span>
          </Button>
        )}
      </div>

      {!liveSttAvailable && (
        <div className="flex max-w-2xl items-start gap-2.5 rounded-xl border border-[#E6B85C]/35 bg-[#E6B85C]/10 px-4 py-3 text-left text-xs leading-relaxed text-[#F4F7FC] sm:text-sm">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#E6B85C]" aria-hidden="true" />
          <p>{t.voice.unavailableNotice}</p>
        </div>
      )}

      {/* Live Interim Transcript */}
      {partialTranscript && (
        <div className="w-full max-w-2xl rounded-xl border border-[#36C5F0]/40 bg-[#07111F]/75 p-4 text-left">
          <div className="mb-1 flex items-center justify-between text-xs">
            <span className="font-semibold text-[#36C5F0]">Listening (interim)</span>
            {detectedLang && <Badge variant="electric">{detectedLang}</Badge>}
          </div>
          <p className="text-base text-[#F4F7FC]">{partialTranscript}</p>
        </div>
      )}

      {/* Editable Final Transcript & Explicit Confirmation Controls */}
      {editableTranscript && (
        <div className="w-full max-w-2xl space-y-3 rounded-2xl border border-[#E6B85C]/45 bg-[#07111F]/85 p-5 text-left">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label htmlFor="pv-editable-transcript" className="text-sm font-semibold text-[#E6B85C]">
              Review & Edit Transcript (Not submitted yet)
            </label>
            {detectedLang && <Badge variant="gold">Detected: {detectedLang}</Badge>}
          </div>
          <textarea
            id="pv-editable-transcript"
            rows={4}
            value={editableTranscript}
            onChange={(e) => setEditableTranscript(e.target.value)}
            className="w-full rounded-xl border border-[#36C5F0]/35 bg-[#101D30] p-3 text-base text-[#F4F7FC] focus-visible:border-[#36C5F0] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#36C5F0]/60"
          />
          <div className="flex flex-wrap gap-2">
            {authStatus === "authenticated" && accessToken && (
              <Button type="button" variant="gold" size="sm" onClick={() => void sendVoiceTurn(editableTranscript)}>
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                <span>Send to THOR Voice Assistant</span>
              </Button>
            )}
            <Button type="button" variant="outline" size="sm" onClick={handleConfirmDraft}>
              <span>Edit in Form (Optional)</span>
            </Button>
            {(hasAudioBlob || ttsPrompt) && (
              <Button type="button" variant="outline" size="sm" onClick={handleReplayAudio}>
                <Volume2 className="h-4 w-4" aria-hidden="true" />
                <span>Replay Audio</span>
              </Button>
            )}
            <Button type="button" variant="outline" size="sm" onClick={() => void handleMicClick()}>
              <RotateCcw className="h-4 w-4" aria-hidden="true" />
              <span>Record Again</span>
            </Button>
            <Button type="button" variant="ghost" size="sm" onClick={handleCancelTranscript}>
              <X className="h-4 w-4" aria-hidden="true" />
              <span>Cancel</span>
            </Button>
          </div>
        </div>
      )}

      {converseReply && (
        <div
          className="w-full max-w-2xl space-y-3 rounded-2xl border border-[#36C5F0]/45 bg-[#0E1E36]/90 p-5 text-left"
          aria-live="polite"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <Badge variant={converseReply.is_simulated ? "gold" : "electric"}>
              {converseReply.is_simulated
                ? "SIMULATED DEMO — NOT OFFICIAL"
                : "Verified Service Answer"}
            </Badge>
            {converseReply.reference_id && (
              <span className="font-mono text-xs font-bold text-[#36C5F0]">
                {converseReply.reference_id}
              </span>
            )}
          </div>
          <p className="text-base leading-relaxed text-[#F4F7FC]">{converseReply.spoken_text}</p>
          {converseReply.external_status && (
            <p className="text-xs font-semibold text-[#E6B85C]">
              Status: {converseReply.external_status}
            </p>
          )}
          {converseReply.requires_consent && (
            <div className="flex flex-wrap gap-3 pt-1">
              <Button
                type="button"
                variant="gold"
                size="lg"
                onClick={() => void sendVoiceTurn(converseReply.spoken_language === "te-IN" ? "అవును" : "YES")}
              >
                {converseReply.spoken_language === "te-IN" ? "అవును — సమర్పించండి" : "YES — Submit"}
              </Button>
              <Button
                type="button"
                variant="outline"
                size="lg"
                onClick={() => void sendVoiceTurn(converseReply.spoken_language === "te-IN" ? "వద్దు" : "NO")}
              >
                {converseReply.spoken_language === "te-IN" ? "వద్దు — రద్దు" : "NO — Cancel"}
              </Button>
            </div>
          )}
        </div>
      )}

      <VoiceCommandInput onSubmitCommand={handleCommand} />

      <div className="flex flex-wrap items-center justify-center gap-2">
        {t.voice.quickCommands.map((item) => (
          <button
            key={item.command}
            type="button"
            onClick={() => handleCommand(item.command)}
            className="min-h-10 rounded-full border border-[#36C5F0]/35 bg-[#101D30] px-4 py-1.5 text-xs font-semibold text-[#36C5F0] transition-colors hover:border-[#36C5F0] hover:bg-[#36C5F0]/15 cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#36C5F0]"
          >
            {item.label}
          </button>
        ))}
      </div>

      <VoiceTranscript transcript={lastInput} feedback={feedback} />

      {!compact && (
        <OptionalPhotoCapture
          accessToken={accessToken}
          citizenStatement={editableTranscript || lastInput || undefined}
        />
      )}

      {!compact && (
        <div className="w-full max-w-2xl border-t border-[#36C5F0]/15 pt-4 text-left text-xs leading-relaxed text-[#A9B8CC]">
          <p className="font-semibold text-[#F4F7FC]">{t.voice.instructionsTitle}</p>
          <p className="mt-1">{t.voice.instructionsBody}</p>
        </div>
      )}
    </Card>
  );
}
