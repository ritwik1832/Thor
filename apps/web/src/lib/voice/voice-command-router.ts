import { VOICE_COMMAND_REGISTRY } from "@/lib/voice/voice-command-registry";
import type {
  VoiceCommandDefinition,
  VoiceIntentClass,
  VoiceRouterResult,
} from "@/lib/voice/voice-types";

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

const COMPLAINT_INDICATORS = [
  "drainage",
  "drain",
  "sewage",
  "garbage",
  "waste",
  "trash",
  "pothole",
  "streetlight",
  "street light",
  "water leak",
  "drinking water",
  "no water",
  "stagnant",
  "mosquito",
  "sanitation",
  "broken road",
  "damaged road",
  "overflow",
  "డ్రైనేజీ",
  "డ్రైనేజ్",
  "చెత్త",
  "మురుగు",
  "నీళ్లు నిలిచి",
  "నీరు నిలిచి",
  "నిల్వ నీరు",
  "దోమ",
  "వీధి దీప",
  "తాగునీరు",
  "గుంత",
  "సమస్య ఉంది",
  "బ్లాక్ అయింది",
  "పేరుకుపోయింది",
  "తీసుకెళ్లలేదు",
  "వెలగడం లేదు",
];

const QUESTION_INDICATORS = [
  "how do i",
  "how to",
  "what is",
  "who handles",
  "which department",
  "when will",
  "ఎలా",
  "ఏ విభాగం",
  "ఎవరు",
];

export function normalizeVoiceInput(raw: string): string {
  return raw
    .trim()
    .toLowerCase()
    .replace(/[.,!?;:"'`।]+/g, "")
    .replace(/\s+/g, " ");
}

/**
 * Classify spoken/typed input WITHOUT ever hijacking civic complaints as navigation.
 */
export function classifyVoiceIntent(rawInput: string): VoiceIntentClass {
  const normalized = normalizeVoiceInput(rawInput);
  if (!normalized) return "empty";
  if (UNSAFE_PATTERNS.some((p) => p.test(rawInput))) return "unsafe";

  const routed = routeVoiceCommand(rawInput);
  if (routed.matched) {
    return routed.intentClass;
  }
  if (QUESTION_INDICATORS.some((kw) => normalized.includes(kw.toLowerCase()))) {
    return "knowledge_question";
  }
  if (COMPLAINT_INDICATORS.some((kw) => normalized.includes(kw.toLowerCase()))) {
    return "complaint_description";
  }
  return "unknown";
}

/**
 * Deterministic, allowlisted command router.
 *
 * 1. Rejects empty and unsafe inputs immediately.
 * 2. Matches exact allowlisted phrases first.
 * 3. Refuses containment-matching inside sentences containing civic complaint
 *    indicators (e.g., "water leaking near my home" -> NOT `open_home`!).
 * 4. Matches only explicit multi-word `safeSubstrings` (never bare words).
 */
export function routeVoiceCommand(
  rawInput: string,
  registry: readonly VoiceCommandDefinition[] = VOICE_COMMAND_REGISTRY,
): VoiceRouterResult {
  const normalized = normalizeVoiceInput(rawInput);

  if (!normalized) {
    return {
      matched: false,
      reason: "empty",
      intentClass: "empty",
      normalizedInput: normalized,
    };
  }

  if (UNSAFE_PATTERNS.some((pattern) => pattern.test(rawInput))) {
    return {
      matched: false,
      reason: "unsafe",
      intentClass: "unsafe",
      normalizedInput: normalized,
    };
  }

  // 1. Exact phrase match (highest precision)
  for (const def of registry) {
    if (def.phrases.some((phrase) => normalizeVoiceInput(phrase) === normalized)) {
      return {
        matched: true,
        commandId: def.id,
        action: def.action,
        intentClass: def.id === "track_complaint" ? "tracking_request" : "navigation_command",
        requiresOfficerRole: Boolean(def.requiresOfficerRole),
        confirmEn: def.confirmEn ?? "Done.",
        confirmTe: def.confirmTe ?? "పూర్తయింది.",
        normalizedInput: normalized,
      };
    }
  }

  // 2. If utterance clearly describes a civic problem, do NOT hijack it as navigation
  const looksLikeComplaint = COMPLAINT_INDICATORS.some((kw) =>
    normalized.includes(kw.toLowerCase()),
  );
  if (looksLikeComplaint) {
    return {
      matched: false,
      reason: "unknown",
      intentClass: "complaint_description",
      normalizedInput: normalized,
    };
  }

  // 3. Safe multi-word containment match ONLY (prevents bare-word collisions)
  for (const def of registry) {
    const subs = [...(def.safeSubstrings ?? [])].sort((a, b) => b.length - a.length);
    if (subs.some((phrase) => normalized.includes(normalizeVoiceInput(phrase)))) {
      return {
        matched: true,
        commandId: def.id,
        action: def.action,
        intentClass: def.id === "track_complaint" ? "tracking_request" : "navigation_command",
        requiresOfficerRole: Boolean(def.requiresOfficerRole),
        confirmEn: def.confirmEn ?? "Done.",
        confirmTe: def.confirmTe ?? "పూర్తయింది.",
        normalizedInput: normalized,
      };
    }
  }

  const looksLikeQuestion = QUESTION_INDICATORS.some((kw) =>
    normalized.includes(kw.toLowerCase()),
  );
  return {
    matched: false,
    reason: "unknown",
    intentClass: looksLikeQuestion ? "knowledge_question" : "unknown",
    normalizedInput: normalized,
  };
}
