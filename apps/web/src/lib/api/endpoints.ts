import { apiRequest } from "@/lib/api/api-client";
import type {
  Complaint,
  ComplaintCreatePayload,
  ComplaintStatusResponse,
  Department,
  EvidenceValidationPayload,
  EvidenceValidationResponse,
  HealthResponse,
  Profile,
  ServiceCatalogItem,
} from "@/lib/api/types";

/**
 * Typed client bound strictly to existing FastAPI Phase 1 & Phase 2 endpoints.
 * Missing future endpoints are explicitly documented in `missing-endpoints.ts`.
 */
export const api = {
  getHealth: (signal?: AbortSignal) => apiRequest<HealthResponse>("/api/v1/health", { signal }),

  listDepartments: (signal?: AbortSignal) =>
    apiRequest<Department[]>("/api/v1/departments", { signal }),

  listServices: (signal?: AbortSignal) =>
    apiRequest<ServiceCatalogItem[]>("/api/v1/departments/services", { signal }),

  getMyProfile: (token: string, signal?: AbortSignal) =>
    apiRequest<Profile>("/api/v1/profiles/me", { token, signal }),

  updateMyProfile: (
    token: string,
    body: Partial<Pick<Profile, "full_name" | "phone" | "preferred_language">>,
  ) => apiRequest<Profile>("/api/v1/profiles/me", { method: "PATCH", token, body }),

  createComplaint: (token: string, body: ComplaintCreatePayload) =>
    apiRequest<Complaint>("/api/v1/complaints", { method: "POST", token, body }),

  listComplaints: (token: string, limit = 50, offset = 0, signal?: AbortSignal) =>
    apiRequest<Complaint[]>(`/api/v1/complaints?limit=${limit}&offset=${offset}`, {
      token,
      signal,
    }),

  getComplaint: (token: string, complaintId: string, signal?: AbortSignal) =>
    apiRequest<Complaint>(`/api/v1/complaints/${encodeURIComponent(complaintId)}`, {
      token,
      signal,
    }),

  getComplaintStatus: (token: string, complaintId: string, signal?: AbortSignal) =>
    apiRequest<ComplaintStatusResponse>(
      `/api/v1/complaints/${encodeURIComponent(complaintId)}/status`,
      { token, signal },
    ),

  validateEvidence: (
    token: string,
    complaintId: string,
    body: EvidenceValidationPayload,
  ) =>
    apiRequest<EvidenceValidationResponse>(
      `/api/v1/complaints/${encodeURIComponent(complaintId)}/evidence/validate`,
      { method: "POST", token, body },
    ),
};
