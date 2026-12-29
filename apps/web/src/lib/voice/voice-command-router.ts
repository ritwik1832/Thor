import { VOICE_COMMAND_REGISTRY } from "@/lib/voice/voice-command-registry";
import type { VoiceCommandDefinition, VoiceRouterResult } from "@/lib/voice/voice-types";

const UNSAFE_PATTERNS = [
  /javascript:/i,
  /data:/i,
  /vbscript:/i,
  /https?:\/\//i,
  /<script/i,
  /\beval\s*\(/i,
  /\bwindow\./i,
  /\bdocument\./i,
];

export function normalizeVoiceInput(raw: string): string {
  return raw
    .trim()
    .toLowerCase()
    .replace(/[.,!?;:"'`]+/g, "")
    .replace(/\s+/g, " ");
}

/**
 * Pure, speech-independent command router operating strictly on an allowlist.
 * Never executes arbitrary URLs or code from recognized or typed text.
 */
export function routeVoiceCommand(
  rawInput: string,
  registry: readonly VoiceCommandDefinition[] = VOICE_COMMAND_REGISTRY,
): VoiceRouterResult {
  const normalized = normalizeVoiceInput(rawInput);

  if (!normalized) {
    return { matched: false, reason: "empty", normalizedInput: normalized };
  }

  if (UNSAFE_PATTERNS.some((pattern) => pattern.test(rawInput))) {
    return { matched: false, reason: "unsafe", normalizedInput: normalized };
  }

  // Exact match first for determinism
  for (const def of registry) {
    if (def.phrases.some((phrase) => normalizeVoiceInput(phrase) === normalized)) {
      return {
        matched: true,
        commandId: def.id,
        action: def.action,
        normalizedInput: normalized,
      };
    }
  }

  // Safe containment match for natural phrases (e.g., "please report an issue now")
  for (const def of registry) {
    const sortedPhrases = [...def.phrases].sort((a, b) => b.length - a.length);
    if (
      sortedPhrases.some((phrase) => {
        const p = normalizeVoiceInput(phrase);
        return p.length >= 4 && normalized.includes(p);
      })
    ) {
      return {
        matched: true,
        commandId: def.id,
        action: def.action,
        normalizedInput: normalized,
      };
    }
  }

  return { matched: false, reason: "unknown", normalizedInput: normalized };
}
