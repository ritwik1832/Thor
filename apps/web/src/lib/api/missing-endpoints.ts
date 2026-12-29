/**
 * Explicit registry of backend endpoints required by full Phase 4+ workflows
 * that are NOT yet implemented in FastAPI.
 *
 * UI surfaces referencing these capabilities must NEVER fake success.
 */
export interface MissingEndpointDoc {
  id: string;
  method: string;
  path: string;
  purpose: string;
  plannedPhase: string;
}

export const MISSING_BACKEND_ENDPOINTS: readonly MissingEndpointDoc[] = [
  {
    id: "voice_stt_tts",
    method: "POST",
    path: "/api/v1/voice/transcribe & /api/v1/voice/synthesize",
    purpose: "Sarvam AI Telugu/English speech-to-text and text-to-speech.",
    plannedPhase: "Phase 4",
  },
  {
    id: "evidence_upload",
    method: "POST",
    path: "/api/v1/complaints/{id}/evidence/upload-url",
    purpose: "Signed Supabase Storage upload/download URL generation for complaint-evidence bucket.",
    plannedPhase: "Phase 4",
  },
  {
    id: "citizen_feedback",
    method: "POST",
    path: "/api/v1/complaints/{id}/feedback",
    purpose: "Record citizen satisfaction feedback after resolution.",
    plannedPhase: "Phase 4",
  },
  {
    id: "officer_actions",
    method: "POST",
    path: "/api/v1/complaints/{id}/assign & /status",
    purpose: "Officer department assignment and authorized status updates.",
    plannedPhase: "Phase 4",
  },
  {
    id: "work_orders_approvals",
    method: "POST",
    path: "/api/v1/work-orders/{id}/decision",
    purpose: "Explicit human officer approve/reject endpoint for work orders.",
    plannedPhase: "Phase 4",
  },
  {
    id: "agent_runs",
    method: "GET",
    path: "/api/v1/agents/runs & /api/v1/intelligence/summary",
    purpose: "Live LangGraph agent execution telemetry, duplicates, and risk assessments.",
    plannedPhase: "Phase 4",
  },
] as const;
