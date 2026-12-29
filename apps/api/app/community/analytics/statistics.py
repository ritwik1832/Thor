"""Overview KPI statistics builder (strictly separates demo and live datasets)."""

from __future__ import annotations

from app.community.schemas import (
    CommunityOverviewResponse,
    ComplaintCluster,
    ComplaintRecord,
    DatasetMode,
    DuplicateLinkRecord,
    TrendComparison,
)

_DEMO_BANNER = (
    "SIMULATED DEMO DATA — Fictional Andhra Pradesh synthetic records, "
    "not official government statistics."
)


def compute_overview(
    *,
    dataset: DatasetMode,
    complaints: list[ComplaintRecord],
    clusters: list[ComplaintCluster],
    duplicate_links: list[DuplicateLinkRecord],
    trends: TrendComparison,
    health_signal_count: int,
    privacy_min_reports: int,
    projected_crs: str,
) -> CommunityOverviewResponse:
    """Compute privacy-safe top KPIs from real database query results (never LLM guesses)."""
    is_sim = dataset == "demo"
    scoped = [c for c in complaints if c.is_simulated == is_sim]
    geolocated = sum(
        1
        for c in scoped
        if c.latitude is not None
        and c.longitude is not None
        and c.location_precision != "LOCATION_UNVERIFIED"
    )
    visible = sum(1 for cl in clusters if not cl.is_suppressed_for_privacy)
    suppressed = sum(1 for cl in clusters if cl.is_suppressed_for_privacy)
    return CommunityOverviewResponse(
        dataset=dataset,
        is_simulated=is_sim,
        demo_banner=_DEMO_BANNER if is_sim else None,
        period_days=trends.window_days,
        total_reports=len(scoped),
        geolocated_reports=geolocated,
        missing_location_reports=len(scoped) - geolocated,
        potential_duplicate_links=len(duplicate_links),
        geographic_clusters=len(clusters),
        visible_clusters=visible,
        suppressed_clusters=suppressed,
        recurring_problems=len(trends.recurring_issues),
        environmental_risk_signals=health_signal_count,
        privacy_min_reports=privacy_min_reports,
        projected_crs=projected_crs,
        data_note=(
            "DEMO DATA ONLY — strictly isolated from live citizen records."
            if is_sim
            else (
                "Live dataset currently awaiting remote Supabase migrations; "
                "no synthetic records are mixed in."
            )
        ),
    )
