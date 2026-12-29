"use client";

import { Badge } from "@/components/ui/badge";
import { useLocale } from "@/lib/i18n/locale-context";
import type { VoiceState } from "@/lib/voice/voice-types";

export function VoiceStatus({ state }: { state: VoiceState }) {
  const { t } = useLocale();

  const variant =
    state === "response_ready" ||
    state === "transcript_ready" ||
    state === "command_completed" ||
    state === "complaint_registered" ||
    state === "completed"
      ? "success"
      : state === "error" ||
          state === "permission_denied" ||
          state === "auth_required" ||
          state === "speech_failed" ||
          state === "connection_error" ||
          state === "quota_unavailable"
        ? "offline"
        : state === "unavailable" ||
            state === "processing" ||
            state === "waiting_for_confirmation" ||
            state === "submitting_complaint" ||
            state === "executing_command" ||
            state === "requesting_permission" ||
            state === "connecting"
          ? "gold"
          : state === "listening" || state === "speaking"
            ? "electric"
            : "neutral";

  return (
    <Badge
      variant={variant}
      role="status"
      aria-live="polite"
      data-testid="voice-status"
      className="text-xs sm:text-sm"
    >
      {t.voice.states[state]}
    </Badge>
  );
}
