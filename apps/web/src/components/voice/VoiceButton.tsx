"use client";

import { AlertCircle, CheckCircle2, Loader2, Mic, MicOff, Volume2 } from "lucide-react";
import type { VoiceState } from "@/lib/voice/voice-types";
import { cn } from "@/lib/utils";

interface VoiceButtonProps {
  state: VoiceState;
  label: string;
  onClick: () => void;
  className?: string;
}

export function VoiceButton({ state, label, onClick, className }: VoiceButtonProps) {
  const isListening = state === "listening";
  const isSpeaking = state === "speaking";
  const isBusy =
    state === "processing" || state === "connecting" || state === "requesting_permission";
  const isUnavailable = state === "unavailable";
  const isError =
    state === "error" ||
    state === "permission_denied" ||
    state === "connection_error" ||
    state === "quota_unavailable";
  const isReady =
    state === "response_ready" || state === "transcript_ready" || state === "completed";

  const Icon = isBusy
    ? Loader2
    : isSpeaking
      ? Volume2
      : isUnavailable
        ? MicOff
        : isError
          ? AlertCircle
          : isReady
            ? CheckCircle2
            : Mic;

  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={label}
      data-voice-state={state}
      className={cn(
        "relative inline-flex h-24 w-24 sm:h-28 sm:w-28 items-center justify-center rounded-full border-2 transition-all duration-300 cursor-pointer",
        "focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-[#36C5F0]/70 focus-visible:ring-offset-4 focus-visible:ring-offset-[#07111F]",
        (isListening || isSpeaking) &&
          "animate-voice-ring border-[#36C5F0] bg-[#36C5F0]/25 text-[#F4F7FC]",
        isBusy && "border-[#E6B85C] bg-[#E6B85C]/20 text-[#E6B85C]",
        isReady && "border-emerald-400 bg-emerald-500/20 text-emerald-200",
        isError && "border-rose-400 bg-rose-500/20 text-rose-200",
        isUnavailable &&
          "border-[#E6B85C]/55 bg-[#101D30] text-[#E6B85C] hover:border-[#E6B85C]",
        state === "idle" &&
          "border-[#36C5F0]/75 bg-gradient-to-br from-[#14243A] to-[#0E223B] text-[#36C5F0] shadow-[0_0_32px_rgba(54,197,240,0.28)] hover:border-[#36C5F0] hover:shadow-[0_0_44px_rgba(54,197,240,0.45)]",
        className,
      )}
    >
      <Icon
        className={cn("h-10 w-10 sm:h-12 sm:w-12", isBusy && "animate-spin")}
        aria-hidden="true"
      />
    </button>
  );
}
