export type UserRole = "citizen" | "officer" | "admin";
export type AreaClassification = "urban" | "rural" | "unknown";
export type PriorityLevel = "low" | "medium" | "high" | "critical";
export type SourceChannel = "web" | "voice" | "officer_assisted" | "api";
export type TranscriptLanguage = "en" | "te" | "mixed";
export type EvidenceStage = "before" | "after" | "supporting" | "inspection";

export type ComplaintStatus =
  | "submitted"
  | "triaged"
  | "assigned"
  | "in_progress"
  | "awaiting_approval"
  | "resolved"
  | "closed"
  | "rejected"
  | "duplicate";

export type IssueStatus =
  | "open"
  | "triaged"
  | "assigned"
  | "in_progress"
  | "resolved"
  | "closed"
  | "rejected";

export interface HealthResponse {
  status: "ok";
  service: string;
  version: string;
  environment: string;
  phase: string;
  human_approval_required: boolean;
  timestamp: string;
  integrations: {
    gemini: "configured" | "not_configured";
    sarvam_voice: "configured" | "not_configured";
    supabase: "configured" | "not_configured";
    database_status: "not_configured" | "reachable" | "unreachable";
    government_portals: "not_integrated";
  };
}

export interface Department {
  id: string;
  code: number;
  slug: string;
  name_en: string;
  name_te: string;
  description_en?: string | null;
  description_te?: string | null;
  is_provisional: boolean;
  is_active: boolean;
}

export interface ServiceCatalogItem {
  id: string;
  code: string;
  slug: string;
  name_en: string;
  name_te: string;
  description_en?: string | null;
  description_te?: string | null;
  default_department_id: string;
  domain_type: "urban" | "rural" | "public_health" | "cross_cutting";
  default_priority: PriorityLevel;
  mapping_status: "verified" | "provisional" | "demonstration";
  is_active: boolean;
}

export interface Profile {
  id: string;
  full_name?: string | null;
  phone?: string | null;
  preferred_language: "en" | "te";
  role: UserRole;
  is_active: boolean;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface ComplaintIssueCreate {
  category_label: string;
  service_id?: string | null;
  department_id?: string | null;
  summary_en?: string | null;
  summary_te?: string | null;
  severity?: PriorityLevel;
}

export interface ComplaintIssue {
  id: string;
  complaint_id: string;
  issue_number: number;
  service_id?: string | null;
  department_id?: string | null;
  category_label: string;
  summary_en?: string | null;
  summary_te?: string | null;
  severity: PriorityLevel;
  status: IssueStatus;
  is_ai_extracted: boolean;
  extraction_confidence?: number | null;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface ComplaintCreatePayload {
  title_en?: string | null;
  title_te?: string | null;
  description_en?: string | null;
  description_te?: string | null;
  original_transcript?: string | null;
  original_language: TranscriptLanguage;
  structured_categories: string[];
  latitude?: number | null;
  longitude?: number | null;
  location_address?: string | null;
  area_classification: AreaClassification;
  primary_department_id?: string | null;
  source_channel?: SourceChannel;
  issues: ComplaintIssueCreate[];
}

export interface Complaint {
  id: string;
  reference_code: string;
  citizen_id: string;
  title_en?: string | null;
  title_te?: string | null;
  description_en?: string | null;
  description_te?: string | null;
  original_transcript?: string | null;
  original_language: TranscriptLanguage;
  structured_categories: string[];
  latitude?: number | null;
  longitude?: number | null;
  location_address?: string | null;
  area_classification: AreaClassification;
  jurisdiction_id?: string | null;
  primary_department_id?: string | null;
  source_channel: SourceChannel;
  priority: PriorityLevel;
  status: ComplaintStatus;
  created_at?: string | null;
  updated_at?: string | null;
  issues: ComplaintIssue[];
}

export interface ComplaintHistoryItem {
  id: string;
  complaint_id: string;
  actor_type: string;
  event_type: string;
  from_status?: string | null;
  to_status?: string | null;
  message_en?: string | null;
  message_te?: string | null;
  is_citizen_visible: boolean;
  created_at?: string | null;
}

export interface ComplaintStatusResponse {
  complaint_id: string;
  reference_code: string;
  status: ComplaintStatus;
  priority: PriorityLevel;
  jurisdiction_id?: string | null;
  primary_department_id?: string | null;
  updated_at?: string | null;
  history: ComplaintHistoryItem[];
}

export interface EvidenceValidationPayload {
  filename: string;
  mime_type: string;
  file_size_bytes: number;
  evidence_stage: EvidenceStage;
}

export interface EvidenceValidationResponse {
  bucket: string;
  storage_path: string;
  evidence_stage: EvidenceStage;
  mime_type: string;
  file_size_bytes: number;
  is_public: false;
}
