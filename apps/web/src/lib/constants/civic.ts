import type { TranslationDict } from "@/lib/i18n/en";

export type CategorySlug = keyof TranslationDict["categories"];

export const CIVIC_CATEGORY_SLUGS: readonly CategorySlug[] = [
  "garbage-collection",
  "drainage",
  "sewage",
  "road-damage",
  "streetlights",
  "drinking-water",
  "stagnant-water",
  "sanitation",
  "public-health-inspection",
] as const;

export const PLANNED_THOR_AGENTS = [
  {
    id: "voice",
    name: "Voice Intelligence Agent",
    role: "Telugu & English speech-to-text, noise handling, and spoken confirmations via Sarvam AI.",
    phase: "Phase 4 Planned",
  },
  {
    id: "understanding",
    name: "Issue Understanding Agent",
    role: "Extracts multiple independent civic/health issues from one citizen complaint.",
    phase: "Phase 4 Planned",
  },
  {
    id: "jurisdiction",
    name: "Jurisdiction Agent",
    role: "Matches coordinates deterministically via PostGIS ST_Covers (never LLM guessing).",
    phase: "Phase 4 Planned",
  },
  {
    id: "community",
    name: "Community Intelligence Agent",
    role: "Detects duplicate complaints and recurring neighborhood clusters.",
    phase: "Phase 4 Planned",
  },
  {
    id: "health",
    name: "Public Health Risk Agent",
    role: "Flags sanitation & stagnant-water risk signals for human review (never confirmed diagnoses).",
    phase: "Phase 4 Planned",
  },
  {
    id: "planning",
    name: "Action Planning Agent",
    role: "Prepares draft work-order recommendations requiring explicit human officer approval.",
    phase: "Phase 4 Planned",
  },
  {
    id: "monitoring",
    name: "Resolution Monitoring Agent",
    role: "Tracks SLA progress, overdue alerts, and citizen-facing update notifications.",
    phase: "Phase 5 Ready",
  },
  {
    id: "govconnect",
    name: "Government Integration Agent",
    role: "Routes consented complaints via GOVCONNECT 360 (Official API, Assisted Portal, or Sandbox).",
    phase: "Phase 5 Ready",
  },
] as const;
