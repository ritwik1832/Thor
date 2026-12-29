"""Typed Pydantic schemas shared across all 8 THOR agents and the LangGraph orchestrator."""

from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import BaseModel, Field

SeverityLevel = Literal["low", "medium", "high", "critical"]
AreaType = Literal["urban", "rural", "unknown"]
RiskLevel = Literal["low", "moderate", "high", "critical"]
AnalysisSource = Literal["gemini", "deterministic_rules", "postgis"]


class VoiceContextInput(BaseModel):
    transcript: str = Field(min_length=1, max_length=8000)
    detected_language: str = "auto"
    conversation_context: list[str] = Field(default_factory=list)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    location_hint: str | None = None
    area_hint: AreaType = "unknown"


class VoiceContextOutput(BaseModel):
    original_transcript: str
    detected_language: str
    missing_fields: list[str] = Field(default_factory=list)
    follow_up_questions_en: list[str] = Field(default_factory=list)
    follow_up_questions_te: list[str] = Field(default_factory=list)
    ready_for_extraction: bool = True


class ExtractedIssue(BaseModel):
    category: str = Field(description="Normalized civic category slug.")
    description: str = Field(description="Concise factual summary of the reported problem.")
    duration_mentioned: str | None = None
    location_mentioned: str | None = None
    severity_indicator: SeverityLevel = "medium"


class IssueExtractionOutput(BaseModel):
    original_statement: str
    issues: list[ExtractedIssue] = Field(default_factory=list)
    reported_duration: str | None = None
    reported_location: str | None = None
    analysis_source: AnalysisSource = "deterministic_rules"


class JurisdictionCandidate(BaseModel):
    department_code: int
    department_name: str
    category: str
    mapping_status: Literal["verified", "provisional", "demonstration"] = "provisional"


class JurisdictionOutput(BaseModel):
    area_classification: AreaType = "unknown"
    jurisdiction_code: str | None = None
    jurisdiction_name: str | None = None
    is_synthetic_boundary: bool = False
    location_ambiguous: bool = True
    needs_citizen_confirmation: bool = True
    confirmation_prompt_en: str | None = None
    confirmation_prompt_te: str | None = None
    responsible_departments: list[JurisdictionCandidate] = Field(default_factory=list)
    lookup_method: Literal["postgis", "missing_coordinates", "no_matching_boundary"] = (
        "missing_coordinates"
    )


class ExistingComplaintSample(BaseModel):
    id: str
    reference_code: str
    description: str
    latitude: float | None = None
    longitude: float | None = None
    categories: list[str] = Field(default_factory=list)


class DuplicateCandidate(BaseModel):
    complaint_id: str
    reference_code: str
    similarity_score: float = Field(ge=0.0, le=1.0)
    distance_meters: float | None = None
    method: Literal["geospatial", "text_similarity", "hybrid"]
    explanation: str


class CommunityInsightOutput(BaseModel):
    duplicate_candidates: list[DuplicateCandidate] = Field(default_factory=list)
    cluster_detected: bool = False
    auto_merged: bool = False  # Always False — never auto-merge complaints
    insight_summary_en: str
    insight_summary_te: str


class HealthRiskSignal(BaseModel):
    risk_category: Literal["public_health", "sanitation", "water_safety", "environmental"]
    risk_level: RiskLevel
    evidence: list[str]
    explanation_en: str
    explanation_te: str
    confidence: float = Field(ge=0.0, le=1.0)


class HealthRiskOutput(BaseModel):
    triggered: bool = False
    signals: list[HealthRiskSignal] = Field(default_factory=list)
    inspection_recommended: bool = False
    is_medical_diagnosis: Literal[False] = False
    declares_outbreak: Literal[False] = False
    human_review_required: Literal[True] = True


class RecommendedAction(BaseModel):
    department_code: int
    department_name: str
    category: str
    title_en: str
    title_te: str
    priority: SeverityLevel
    depends_on: list[str] = Field(default_factory=list)
    status: Literal["ai_recommendation"] = "ai_recommendation"
    approval_required: Literal[True] = True
    officially_issued: Literal[False] = False


class ActionPlanOutput(BaseModel):
    recommended_actions: list[RecommendedAction] = Field(default_factory=list)
    coordination_summary_en: str
    coordination_summary_te: str
    requires_human_officer_approval: Literal[True] = True


class ResolutionMonitorOutput(BaseModel):
    is_overdue: bool = False
    days_open: int = 0
    has_before_evidence: bool = False
    has_after_evidence: bool = False
    escalation_recommended: bool = False
    can_mark_resolved: bool = False
    monitoring_summary_en: str
    monitoring_summary_te: str


class GovDestinationRecommendation(BaseModel):
    provider_code: str
    portal_name: str
    official_url: str
    integration_mode: Literal["official_api", "assisted_portal", "sandbox"]
    readiness_status: str
    categories: list[str]
    eligible: bool = True
    reason: str


class GovDestinationOutput(BaseModel):
    destinations: list[GovDestinationRecommendation] = Field(default_factory=list)
    requires_citizen_consent: Literal[True] = True
    external_reference_id: str | None = None
    submitted: bool = False


class ThorWorkflowState(TypedDict, total=False):
    """Minimized LangGraph state (no unnecessary citizen PII persisted)."""

    thread_id: str
    run_id: str
    transcript: str
    detected_language: str
    latitude: float | None
    longitude: float | None
    location_hint: str | None
    area_hint: str
    request_sandbox_submission: bool
    voice_context: dict
    issue_extraction: dict
    jurisdiction: dict
    community_insights: dict
    health_risk: dict
    action_plan: dict
    gov_destinations: dict
    citizen_consent: dict | None
    authorization_passed: bool
    submission_result: dict | None
    status_monitoring: dict | None
    voice_response_en: str
    voice_response_te: str
    trace: list[str]
