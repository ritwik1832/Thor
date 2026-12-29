"use client";

import { useState, type FormEvent } from "react";
import { CornerDownLeft } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useLocale } from "@/lib/i18n/locale-context";

interface VoiceCommandInputProps {
  onSubmitCommand: (command: string) => void;
}

export function VoiceCommandInput({ onSubmitCommand }: VoiceCommandInputProps) {
  const { t } = useLocale();
  const [value, setValue] = useState("");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = value.trim();
    if (!trimmed) return;
    onSubmitCommand(trimmed);
    setValue("");
  }

  return (
    <form onSubmit={handleSubmit} className="flex w-full max-w-2xl flex-col gap-2.5 sm:flex-row">
      <label htmlFor="pv-voice-command-input" className="sr-only">
        {t.voice.inputPlaceholder}
      </label>
      <input
        id="pv-voice-command-input"
        type="text"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        placeholder={t.voice.inputPlaceholder}
        className="h-12 flex-1 rounded-xl border border-[#36C5F0]/35 bg-[#07111F] px-4 text-base text-[#F4F7FC] placeholder:text-[#A9B8CC]/70 focus-visible:border-[#36C5F0] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#36C5F0]/60"
      />
      <Button type="submit" variant="primary" size="lg" className="shrink-0">
        <span>{t.voice.runCommand}</span>
        <CornerDownLeft className="h-4 w-4" aria-hidden="true" />
      </Button>
    </form>
  );
}
