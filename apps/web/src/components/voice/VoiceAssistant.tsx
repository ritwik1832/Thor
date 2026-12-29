"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Info } from "lucide-react";
import { Card } from "@/components/ui/card";
import { VoiceButton } from "@/components/voice/VoiceButton";
import { VoiceCommandInput } from "@/components/voice/VoiceCommandInput";
import { VoiceStatus } from "@/components/voice/VoiceStatus";
import { VoiceTranscript } from "@/components/voice/VoiceTranscript";
import { useLocale } from "@/lib/i18n/locale-context";
import { defaultVoiceAdapter } from "@/lib/voice/voice-adapter";
import { routeVoiceCommand } from "@/lib/voice/voice-command-router";
import type { VoiceProviderAdapter, VoiceState } from "@/lib/voice/voice-types";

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
  const [voiceState, setVoiceState] = useState<VoiceState>(
    adapter.isAvailable ? "idle" : "unavailable",
  );
  const [lastInput, setLastInput] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  async function handleMicClick() {
    if (!adapter.isAvailable) {
      setVoiceState("unavailable");
      setLastInput(null);
      setFeedback(t.voice.unavailableNotice);
      return;
    }

    setVoiceState("listening");
    setFeedback(null);
    try {
      const transcript = await adapter.startListening(locale);
      if (!transcript) {
        setVoiceState("idle");
        return;
      }
      handleCommand(transcript);
    } catch (err) {
      setVoiceState("error");
      setFeedback(err instanceof Error ? err.message : t.voice.unavailableNotice);
    }
  }

  function handleCommand(raw: string) {
    setVoiceState("processing");
    setLastInput(raw);
    const result = routeVoiceCommand(raw);

    if (!result.matched) {
      setVoiceState("error");
      setFeedback(t.voice.unknownCommand);
      return;
    }

    setVoiceState("response_ready");
    switch (result.action.type) {
      case "navigate":
        setFeedback(`→ ${result.action.path}`);
        router.push(result.action.path);
        break;
      case "set_locale":
        setLocale(result.action.locale);
        setFeedback(
          result.action.locale === "te"
            ? "భాష తెలుగుకు మార్చబడింది."
            : "Language switched to English.",
        );
        break;
      case "go_back":
        router.back();
        setFeedback("←");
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

      <VoiceButton state={voiceState} label={t.voice.micLabel} onClick={handleMicClick} />

      {!adapter.isAvailable && (
        <div className="flex max-w-2xl items-start gap-2.5 rounded-xl border border-[#E6B85C]/35 bg-[#E6B85C]/10 px-4 py-3 text-left text-xs leading-relaxed text-[#F4F7FC] sm:text-sm">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#E6B85C]" aria-hidden="true" />
          <p>{t.voice.unavailableNotice}</p>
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
        <div className="w-full max-w-2xl border-t border-[#36C5F0]/15 pt-4 text-left text-xs leading-relaxed text-[#A9B8CC]">
          <p className="font-semibold text-[#F4F7FC]">{t.voice.instructionsTitle}</p>
          <p className="mt-1">{t.voice.instructionsBody}</p>
        </div>
      )}
    </Card>
  );
}
