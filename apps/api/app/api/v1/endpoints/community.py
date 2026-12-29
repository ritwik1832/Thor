"""FastAPI endpoints for Phase 7 Community Intelligence & Geographic AI.

Security & privacy invariants:
- Every endpoint requires verified Supabase Auth (`get_current_user`).
- Officer/admin RBAC enforced for cluster drilldown, duplicates, insights,
  department analytics, analysis runs, and cluster human reviews.
- General heatmap returns ONLY privacy-aggregated cells (>= 5 distinct reports).
- Strict separation between `demo` (is_simulated=True) and `live` datasets.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.community.schemas import (
    AnalyzeCommunityRequest,
    CommunityInsight,
    CommunityOverviewResponse,
    ComplaintCluster,
    DatasetMode,
    DepartmentAnalyticsItem,
    DuplicateLinkRecord,
    HeatmapResponse,
    ReviewClusterRequest,
    TrendComparison,
)
from app.community.service import CommunityIntelligenceService, get_community_service
from app.core.security import AuthenticatedUser, get_current_user

router = APIRouter(prefix="/community", tags=["community"])


def _require_staff(user: AuthenticatedUser) -> None:
    if user.role not in ("officer", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Officer or administrator role required for community intelligence details.",
        )


@router.get(
    "/overview",
    response_model=CommunityOverviewResponse,
    summary="Get privacy-safe community intelligence overview KPIs",
)
async def community_overview(
    dataset: DatasetMode = Query(default="demo"),
    window_days: int = Query(default=30, ge=1, le=365),
    category: str | None = Query(default=None, max_length=80),
    user: AuthenticatedUser = Depends(get_current_user),
    service: CommunityIntelligenceService = Depends(get_community_service),
) -> CommunityOverviewResponse:
    _require_staff(user)
    return service.get_overview(dataset=dataset, window_days=window_days, category=category)


@router.get(
    "/clusters",
    response_model=list[ComplaintCluster],
    summary="List metric DBSCAN complaint clusters (suppressed clusters hidden by default)",
)
async def list_clusters(
    dataset: DatasetMode = Query(default="demo"),
    window_days: int = Query(default=30, ge=1, le=365),
    category: str | None = Query(default=None, max_length=80),
    locality: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: AuthenticatedUser = Depends(get_current_user),
    service: CommunityIntelligenceService = Depends(get_community_service),
) -> list[ComplaintCluster]:
    _require_staff(user)
    clusters, _, _ = service.get_clusters(
        dataset=dataset,
        window_days=window_days,
        category=category,
        locality=locality,
        include_member_ids=False,
        include_suppressed=False,
    )
    return clusters[offset : offset + limit]


@router.get(
    "/clusters/{cluster_id}",
    response_model=ComplaintCluster,
    summary="Get cluster details including authorized member complaint IDs (Officer/Admin)",
)
async def get_cluster_detail(
    cluster_id: str,
    dataset: DatasetMode = Query(default="demo"),
    user: AuthenticatedUser = Depends(get_current_user),
    service: CommunityIntelligenceService = Depends(get_community_service),
) -> ComplaintCluster:
    _require_staff(user)
    cl = service.get_cluster_by_id(cluster_id, dataset=dataset, include_member_ids=True)
    if cl is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cluster '{cluster_id}' not found in '{dataset}' dataset.",
        )
    return cl


@router.get(
    "/heatmap",
    response_model=HeatmapResponse,
    summary="Get privacy-aggregated geographic heatmap (>= 5 distinct reports per cell)",
)
async def community_heatmap(
    dataset: DatasetMode = Query(default="demo"),
    window_days: int = Query(default=30, ge=1, le=365),
    category: str | None = Query(default=None, max_length=80),
    locality: str | None = Query(default=None, max_length=120),
    privacy_min_reports: int = Query(default=5, ge=5, le=50),
    user: AuthenticatedUser = Depends(get_current_user),
    service: CommunityIntelligenceService = Depends(get_community_service),
) -> HeatmapResponse:
    # Safe aggregated counts only (no PII, no exact complaint coords, >=5 suppression)
    return service.get_heatmap(
        dataset=dataset,
        window_days=window_days,
        category=category,
        locality=locality,
        privacy_min_reports=privacy_min_reports,
    )


@router.get(
    "/trends",
    response_model=TrendComparison,
    summary="Get equivalent-period complaint trends and recurring problems",
)
async def community_trends(
    dataset: DatasetMode = Query(default="demo"),
    window_days: int = Query(default=7, ge=1, le=90),
    category: str | None = Query(default=None, max_length=80),
    locality: str | None = Query(default=None, max_length=120),
    user: AuthenticatedUser = Depends(get_current_user),
    service: CommunityIntelligenceService = Depends(get_community_service),
) -> TrendComparison:
    _require_staff(user)
    return service.get_trends(
        dataset=dataset,
        window_days=window_days,
        category=category,
        locality=locality,
    )


@router.get(
    "/duplicates",
    response_model=list[DuplicateLinkRecord],
    summary="List potential duplicate and related-incident pairs (never auto-merged)",
)
async def community_duplicates(
    dataset: DatasetMode = Query(default="demo"),
    window_days: int = Query(default=30, ge=1, le=365),
    category: str | None = Query(default=None, max_length=80),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: AuthenticatedUser = Depends(get_current_user),
    service: CommunityIntelligenceService = Depends(get_community_service),
) -> list[DuplicateLinkRecord]:
    _require_staff(user)
    links = service.get_duplicates(dataset=dataset, window_days=window_days, category=category)
    return links[offset : offset + limit]


@router.get(
    "/insights",
    response_model=list[CommunityInsight],
    summary="List evidence-backed bilingual community insights (human review required)",
)
async def community_insights(
    dataset: DatasetMode = Query(default="demo"),
    window_days: int = Query(default=30, ge=1, le=365),
    category: str | None = Query(default=None, max_length=80),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: AuthenticatedUser = Depends(get_current_user),
    service: CommunityIntelligenceService = Depends(get_community_service),
) -> list[CommunityInsight]:
    _require_staff(user)
    items = service.get_insights(dataset=dataset, window_days=window_days, category=category)
    return items[offset : offset + limit]


@router.post(
    "/analyze",
    summary="Trigger a parameterized community intelligence analysis run (Officer/Admin)",
)
async def run_community_analysis(
    payload: AnalyzeCommunityRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    service: CommunityIntelligenceService = Depends(get_community_service),
) -> dict:
    _require_staff(user)
    return service.run_analysis(payload, triggered_by=str(user.id))


@router.post(
    "/clusters/{cluster_id}/review",
    response_model=ComplaintCluster,
    summary="Record human officer review status for a complaint cluster (Officer/Admin)",
)
async def review_cluster(
    cluster_id: str,
    payload: ReviewClusterRequest,
    dataset: DatasetMode = Query(default="demo"),
    user: AuthenticatedUser = Depends(get_current_user),
    service: CommunityIntelligenceService = Depends(get_community_service),
) -> ComplaintCluster:
    _require_staff(user)
    updated = service.review_cluster(
        cluster_id,
        payload,
        dataset=dataset,
        reviewer_id=str(user.id),
    )
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cluster '{cluster_id}' not found in '{dataset}' dataset.",
        )
    return updated


@router.get(
    "/departments/analytics",
    response_model=list[DepartmentAnalyticsItem],
    summary="Get department-wise problem distribution and investigation priority recommendations",
)
async def department_analytics(
    dataset: DatasetMode = Query(default="demo"),
    window_days: int = Query(default=30, ge=1, le=365),
    user: AuthenticatedUser = Depends(get_current_user),
    service: CommunityIntelligenceService = Depends(get_community_service),
) -> list[DepartmentAnalyticsItem]:
    _require_staff(user)
    return service.get_department_analytics(dataset=dataset, window_days=window_days)
