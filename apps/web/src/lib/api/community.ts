import { apiRequest } from "@/lib/api/api-client";

export type DatasetMode = "demo" | "live";

export interface CommunityOverview {
  dataset: DatasetMode;
  is_simulated: boolean;
  demo_banner: string | null;
  period_days: number;
  total_reports: number;
  geolocated_reports: number;
  missing_location_reports: number;
  potential_duplicate_links: number;
  geographic_clusters: number;
  visible_clusters: number;
  suppressed_clusters: number;
  recurring_problems: number;
  environmental_risk_signals: number;
  privacy_min_reports: number;
  projected_crs: string;
  data_note: string;
}

export interface ComplaintCluster {
  cluster_id: string;
  algorithm_version: string;
  projected_crs: string;
  eps_meters: number;
  min_samples: number;
  category: string;
  locality_label: string;
  complaint_count: number;
  distinct_report_count: number;
  centroid_lat: number | null;
  centroid_lng: number | null;
  extent_radius_meters: number;
  period_start: string;
  period_end: string;
  confidence: number;
  is_recurring: boolean;
  has_health_risk_signal: boolean;
  is_suppressed_for_privacy: boolean;
  privacy_note: string | null;
  is_simulated: boolean;
  review_status: "pending_review" | "confirmed" | "dismissed" | "escalated";
  review_notes: string | null;
  member_complaint_ids: string[];
}

export interface HeatmapCell {
  cell_id: string;
  center_lat: number;
  center_lng: number;
  radius_meters: number;
  report_count: number;
  distinct_report_count: number;
  primary_category: string;
  category_counts: Record<string, number>;
  has_health_risk_signal: boolean;
  locality_label: string;
  is_simulated: boolean;
}

export interface HeatmapResponse {
  dataset: DatasetMode;
  is_simulated: boolean;
  demo_banner: string | null;
  projected_crs: string;
  cell_size_meters: number;
  privacy_min_reports: number;
  suppressed_cell_count: number;
  suppressed_report_count: number;
  cells: HeatmapCell[];
  caveat: string;
}

export interface TimeSeriesPoint {
  bucket_label: string;
  period_start: string;
  count: number;
  category_counts: Record<string, number>;
}

export interface TrendComparison {
  dataset: DatasetMode;
  is_simulated: boolean;
  window_days: number;
  current_count: number;
  previous_count: number;
  delta_count: number;
  percent_change: number | null;
  trend_direction: "increasing" | "decreasing" | "stable" | "insufficient_baseline";
  observation_count: number;
  completeness_note: string;
  series_daily: TimeSeriesPoint[];
  series_weekly: TimeSeriesPoint[];
  series_monthly: TimeSeriesPoint[];
  category_distribution: Record<string, number>;
  recurring_issues: Array<{
    locality: string;
    category: string;
    current_window_count: number;
    previous_window_count: number;
    unresolved_count: number;
    reason: string;
  }>;
  persistent_unresolved_count: number;
}

export interface CommunityInsight {
  insight_id: string;
  insight_type: string;
  category: string | null;
  locality_label: string;
  title_en: string;
  title_te: string;
  explanation_en: string;
  explanation_te: string;
  supporting_evidence: string[];
  report_count: number;
  confidence: number;
  uncertainty_note: string;
  is_health_signal: boolean;
  is_confirmed_diagnosis: false;
  declares_outbreak: false;
  human_review_required: true;
  is_simulated: boolean;
}

export interface DuplicateLinkRecord {
  source_complaint_id: string;
  source_reference: string;
  target_complaint_id: string;
  target_reference: string;
  similarity_score: number;
  distance_meters: number | null;
  relationship_type: "duplicate_report" | "related_incident" | "independent_same_locality";
  semantic_method: string;
  reason: string;
  is_simulated: boolean;
}

export interface DepartmentAnalyticsItem {
  department_code: number;
  department_name: string;
  total_reports: number;
  unresolved_reports: number;
  hotspot_count: number;
  health_signal_count: number;
  categories: Record<string, number>;
  recommended_priority: "low" | "medium" | "high" | "critical";
  recommendation_label: string;
  is_simulated: boolean;
}

function buildQuery(params: Record<string, string | number | undefined>) {
  const qs = new URLSearchParams();
  for (const [key, val] of Object.entries(params)) {
    if (val !== undefined && val !== "") {
      qs.set(key, String(val));
    }
  }
  const s = qs.toString();
  return s ? `?${s}` : "";
}

export const communityApi = {
  overview: (
    token: string,
    opts: { dataset: DatasetMode; windowDays: number; category?: string },
    signal?: AbortSignal,
  ) =>
    apiRequest<CommunityOverview>(
      `/api/v1/community/overview${buildQuery({
        dataset: opts.dataset,
        window_days: opts.windowDays,
        category: opts.category,
      })}`,
      { token, signal },
    ),

  clusters: (
    token: string,
    opts: { dataset: DatasetMode; windowDays: number; category?: string; locality?: string },
    signal?: AbortSignal,
  ) =>
    apiRequest<ComplaintCluster[]>(
      `/api/v1/community/clusters${buildQuery({
        dataset: opts.dataset,
        window_days: opts.windowDays,
        category: opts.category,
        locality: opts.locality,
      })}`,
      { token, signal },
    ),

  heatmap: (
    token: string,
    opts: { dataset: DatasetMode; windowDays: number; category?: string; locality?: string },
    signal?: AbortSignal,
  ) =>
    apiRequest<HeatmapResponse>(
      `/api/v1/community/heatmap${buildQuery({
        dataset: opts.dataset,
        window_days: opts.windowDays,
        category: opts.category,
        locality: opts.locality,
      })}`,
      { token, signal },
    ),

  trends: (
    token: string,
    opts: { dataset: DatasetMode; windowDays: number; category?: string; locality?: string },
    signal?: AbortSignal,
  ) =>
    apiRequest<TrendComparison>(
      `/api/v1/community/trends${buildQuery({
        dataset: opts.dataset,
        window_days: opts.windowDays,
        category: opts.category,
        locality: opts.locality,
      })}`,
      { token, signal },
    ),

  duplicates: (
    token: string,
    opts: { dataset: DatasetMode; windowDays: number; category?: string },
    signal?: AbortSignal,
  ) =>
    apiRequest<DuplicateLinkRecord[]>(
      `/api/v1/community/duplicates${buildQuery({
        dataset: opts.dataset,
        window_days: opts.windowDays,
        category: opts.category,
      })}`,
      { token, signal },
    ),

  insights: (
    token: string,
    opts: { dataset: DatasetMode; windowDays: number; category?: string },
    signal?: AbortSignal,
  ) =>
    apiRequest<CommunityInsight[]>(
      `/api/v1/community/insights${buildQuery({
        dataset: opts.dataset,
        window_days: opts.windowDays,
        category: opts.category,
      })}`,
      { token, signal },
    ),

  departments: (
    token: string,
    opts: { dataset: DatasetMode; windowDays: number },
    signal?: AbortSignal,
  ) =>
    apiRequest<DepartmentAnalyticsItem[]>(
      `/api/v1/community/departments/analytics${buildQuery({
        dataset: opts.dataset,
        window_days: opts.windowDays,
      })}`,
      { token, signal },
    ),

  reviewCluster: (
    token: string,
    clusterId: string,
    dataset: DatasetMode,
    payload: { review_status: "confirmed" | "dismissed" | "escalated"; notes?: string },
  ) =>
    apiRequest<ComplaintCluster>(
      `/api/v1/community/clusters/${encodeURIComponent(clusterId)}/review${buildQuery({ dataset })}`,
      { method: "POST", token, body: payload },
    ),
};
