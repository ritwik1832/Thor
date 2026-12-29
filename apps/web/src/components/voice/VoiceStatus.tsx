"use client";

import { Badge } from "@/components/ui/badge";
import { useLocale } from "@/lib/i18n/locale-context";
import type { VoiceState } from "@/lib/voice/voice-types";

export function VoiceStatus({ state }: { state: VoiceState }) {
  const { t } = useLocale();

  const variant =
    state === "response_ready"
      ? "success"
      : state === "error"
        ? "offline"
        : state === "unavailable" || state === "processing"
          ? "gold"
          : state === "listening"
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
