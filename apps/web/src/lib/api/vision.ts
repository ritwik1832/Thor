import { publicEnv } from "@/lib/env";

export interface VisionStatus {
  configured: boolean;
  vision_model: string | null;
  photos_required: false;
  supported_formats: string[];
  max_file_bytes: number;
  max_dimension_px: number;
  exif_gps_stripped: true;
  note: string;
}

export interface VisionFinding {
  finding: string;
  description: string;
  model_score: number;
  score_label: "estimated_model_score";
}

export interface VisionAssessment {
  analysis_id: string;
  image_id: string;
  storage_object_key: string;
  detected_categories: string[];
  observations: VisionFinding[];
  overall_model_score: number | null;
  confidence_label: "estimated_model_score";
  uncertainty_explanations: string[];
  limitations: string[];
  inspection_recommended: boolean;
  human_review_required: true;
  is_medical_diagnosis: false;
  declares_outbreak: false;
  exif_stripped: true;
  model_identifier: string;
}

export async function getVisionStatus(signal?: AbortSignal): Promise<VisionStatus> {
  const res = await fetch(`${publicEnv.apiUrl}/api/v1/vision/status`, { signal });
  if (!res.ok) {
    throw new Error(`Vision status unavailable (HTTP ${res.status}).`);
  }
  return (await res.json()) as VisionStatus;
}

export async function analyzeOptionalPhoto(
  token: string,
  file: File,
  opts: { citizenStatement?: string; reportedCategories?: string[] } = {},
): Promise<VisionAssessment> {
  const form = new FormData();
  form.append("file", file);
  if (opts.citizenStatement) form.append("citizen_statement", opts.citizenStatement);
  if (opts.reportedCategories?.length) {
    form.append("reported_categories", opts.reportedCategories.join(","));
  }
  const res = await fetch(`${publicEnv.apiUrl}/api/v1/vision/analyze`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: form,
  });
  const payload = await res.json().catch(() => null);
  if (!res.ok) {
    const detail =
      payload && typeof payload === "object" && "detail" in payload
        ? String((payload as { detail: unknown }).detail)
        : `Photo analysis failed (HTTP ${res.status}).`;
    throw new Error(detail);
  }
  return payload as VisionAssessment;
}
