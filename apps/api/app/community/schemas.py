"""Typed Pydantic schemas for Community Intelligence & Geographic AI."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

LocationPrecision = Literal[
    "GPS_VERIFIED",
    "ADDRESS_CONFIRMED",
    "LOCALITY_APPROXIMATE",
    "LOCATION_UNVERIFIED",
]

DatasetMode = Literal["demo", "live"]

RelationshipType = Literal[
    "duplicate_report",
    "related_incident",
    "independent_same_locality",
]

ReviewStatus = Literal["pending_review", "confirmed", "dismissed", "escalated"]


class ComplaintRecord(BaseModel):
    """Internal complaint record used by geospatial & analytics engines.

    Note: Private fields (citizen name, phone, address, exact transcript) are
    intentionally excluded from general dashboard and heatmap outputs.
    """

    id: str
    reference_code: str
    description: str
    categories: list[str] = Field(default_factory=list)
    latitude: float | None = None
    longitude: float | None = None
    location_precision: LocationPrecision = "LOCATION_UNVERIFIED"
    locality_name: str | None = None
    ward_label: str | None = None
    jurisdiction_id: str | None = None
    jurisdiction_verified: bool = False
    department_code: int | None = None
    department_name: str | None = None
    status: str = "submitted"
    priority: str = "medium"
    created_at: datetime
    is_simulated: bool = False
    embedding: list[float] | None = None
    # Strictly internal; NEVER emitted by aggregated endpoints
    citizen_id: str | None = None


class ValidatedLocation(BaseModel):
    is_valid: bool
    latitude: float | None = None
    longitude: float | None = None
    location_precision: LocationPrecision = "LOCATION_UNVERIFIED"
    usable_for_clustering: bool = False
    usable_for_exact_jurisdiction: bool = False
    reason: str
    voice_follow_up_en: str | None = None
    voice_follow_up_te: str | None = None


class JurisdictionBoundaryPolygon(BaseModel):
    """Verified administrative polygon (ring of (lng, lat) coordinates)."""

    id: str
    code: str
    name_en: str
    classification: Literal["urban", "rural"]
    level: str = "ward"
    is_verified_official: bool = False
    is_synthetic: bool = True
    # Closed outer ring: list of (longitude, latitude) pairs
    outer_ring: list[tuple[float, float]] = Field(default_factory=list)


class JurisdictionResolution(BaseModel):
    resolved: bool = False
    jurisdiction_id: str | None = None
    code: str | None = None
    name_en: str | None = None
    classification: Literal["urban", "rural", "unknown"] = "unknown"
    is_verified_official: bool = False
    is_synthetic: bool = False
    status: Literal[
        "verified_boundary_match",
        "synthetic_boundary_match",
        "unverified_location_precision",
        "boundary_unavailable",
        "no_matching_polygon",
    ]
    explanation: str


class NearbyComplaintMatch(BaseModel):
    complaint_id: str
    reference_code: str
    distance_meters: float
    categories: list[str]
    location_precision: LocationPrecision
    status: str
    created_at: datetime
    is_simulated: bool


class ComplaintCluster(BaseModel):
    cluster_id: str
    algorithm_version: str
    projected_crs: str
    eps_meters: float
    min_samples: int
    category: str
    locality_label: str
    complaint_count: int
    distinct_report_count: int
    centroid_lat: float | None = None
    centroid_lng: float | None = None
    extent_radius_meters: float = 0.0
    period_start: datetime
    period_end: datetime
    confidence: float = Field(ge=0.0, le=1.0)
    is_recurring: bool = False
    has_health_risk_signal: bool = False
    is_suppressed_for_privacy: bool = False
    privacy_note: str | None = None
    is_simulated: bool = False
    review_status: ReviewStatus = "pending_review"
    review_notes: str | None = None
    created_at: datetime
    updated_at: datetime
    # Populated ONLY for authorized officer/admin drilldown endpoints
    member_complaint_ids: list[str] = Field(default_factory=list)


class DuplicateLinkRecord(BaseModel):
    source_complaint_id: str
    source_reference: str
    target_complaint_id: str
    target_reference: str
    similarity_score: float = Field(ge=0.0, le=1.0)
    geo_score: float = Field(ge=0.0, le=1.0)
    category_score: float = Field(ge=0.0, le=1.0)
    semantic_score: float = Field(ge=0.0, le=1.0)
    time_score: float = Field(ge=0.0, le=1.0)
    description_score: float = Field(ge=0.0, le=1.0)
    distance_meters: float | None = None
    relationship_type: RelationshipType
    semantic_method: Literal["pgvector_cosine", "lexical_fallback", "unavailable"] = (
        "lexical_fallback"
    )
    reason: str
    detected_at: datetime
    review_status: Literal["candidate", "confirmed", "rejected"] = "candidate"
    auto_merged: Literal[False] = False
    is_simulated: bool = False


class HeatmapCell(BaseModel):
    """Privacy-safe aggregated grid cell — zero PII, zero exact complaint coords."""

    cell_id: str
    center_lat: float
    center_lng: float
    radius_meters: float
    report_count: int
    distinct_report_count: int
    primary_category: str
    category_counts: dict[str, int]
    has_health_risk_signal: bool = False
    locality_label: str
    is_simulated: bool = False


class HeatmapResponse(BaseModel):
    dataset: DatasetMode
    is_simulated: bool
    demo_banner: str | None = None
    projected_crs: str
    cell_size_meters: float
    privacy_min_reports: int
    suppressed_cell_count: int
    suppressed_report_count: int
    cells: list[HeatmapCell]
    caveat: str


class TimeSeriesPoint(BaseModel):
    bucket_label: str
    period_start: datetime
    count: int
    category_counts: dict[str, int] = Field(default_factory=dict)


class TrendComparison(BaseModel):
    dataset: DatasetMode
    is_simulated: bool
    window_days: int
    current_period_start: datetime
    current_period_end: datetime
    previous_period_start: datetime
    previous_period_end: datetime
    current_count: int
    previous_count: int
    delta_count: int
    percent_change: float | None = None
    trend_direction: Literal["increasing", "decreasing", "stable", "insufficient_baseline"]
    observation_count: int
    completeness_note: str
    series_daily: list[TimeSeriesPoint] = Field(default_factory=list)
    series_weekly: list[TimeSeriesPoint] = Field(default_factory=list)
    series_monthly: list[TimeSeriesPoint] = Field(default_factory=list)
    category_distribution: dict[str, int] = Field(default_factory=dict)
    recurring_issues: list[dict] = Field(default_factory=list)
    persistent_unresolved_count: int = 0


class CommunityInsight(BaseModel):
    insight_id: str
    insight_type: Literal[
        "hotspot",
        "recurring_issue",
        "duplicate_pattern",
        "trend_increase",
        "environmental_risk_signal",
        "department_coordination",
    ]
    category: str | None = None
    locality_label: str
    title_en: str
    title_te: str
    explanation_en: str
    explanation_te: str
    supporting_evidence: list[str]
    report_count: int
    period_start: datetime
    period_end: datetime
    confidence: float = Field(ge=0.0, le=1.0)
    uncertainty_note: str
    is_health_signal: bool = False
    is_confirmed_diagnosis: Literal[False] = False
    declares_outbreak: Literal[False] = False
    human_review_required: Literal[True] = True
    is_simulated: bool = False
    review_status: str = "pending_review"


class DepartmentAnalyticsItem(BaseModel):
    department_code: int
    department_name: str
    total_reports: int
    unresolved_reports: int
    hotspot_count: int
    health_signal_count: int
    categories: dict[str, int]
    recommended_priority: Literal["low", "medium", "high", "critical"]
    recommendation_label: str = "AI RECOMMENDATION — REQUIRES OFFICER REVIEW"
    is_simulated: bool = False


class CommunityOverviewResponse(BaseModel):
    dataset: DatasetMode
    is_simulated: bool
    demo_banner: str | None = None
    period_days: int
    total_reports: int
    geolocated_reports: int
    missing_location_reports: int
    potential_duplicate_links: int
    geographic_clusters: int
    visible_clusters: int
    suppressed_clusters: int
    recurring_problems: int
    environmental_risk_signals: int
    privacy_min_reports: int
    projected_crs: str
    data_note: str


class AnalyzeCommunityRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset: DatasetMode = "demo"
    window_days: int = Field(default=30, ge=1, le=365)
    eps_meters: float | None = Field(default=None, gt=20.0, le=5000.0)
    min_samples: int | None = Field(default=None, ge=2, le=50)
    category: str | None = Field(default=None, max_length=80)
    privacy_min_reports: int | None = Field(default=None, ge=5, le=50)


class ReviewClusterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_status: Literal["confirmed", "dismissed", "escalated"]
    notes: str | None = Field(default=None, max_length=500)
