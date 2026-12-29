"""Community Intelligence & Geographic AI orchestrating service.

Enforces:
- Strict separation between `demo` (is_simulated=True) and `live` (is_simulated=False).
- Privacy aggregation minimum (>= 5 distinct reports) on public/general endpoints.
- Honest empty live state until remote Supabase migrations are applied.
- Human review tracking on clusters (never auto-merges or auto-deletes complaints).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from functools import lru_cache
from typing import Any

from app.community.analytics.department_analytics import compute_department_analytics
from app.community.analytics.statistics import compute_overview
from app.community.analytics.time_series import compute_time_series
from app.community.config import CommunityConfig
from app.community.demo_data import build_synthetic_demo_complaints
from app.community.geography.geographic_clustering import cluster_complaints_dbscan
from app.community.geography.heatmap_service import build_aggregated_heatmap
from app.community.intelligence.duplicate_detector import detect_duplicate_links
from app.community.intelligence.hotspot_detector import assess_cluster_health_signals
from app.community.intelligence.insight_generator import generate_community_insights
from app.community.schemas import (
    AnalyzeCommunityRequest,
    CommunityInsight,
    CommunityOverviewResponse,
    ComplaintCluster,
    ComplaintRecord,
    DatasetMode,
    DepartmentAnalyticsItem,
    DuplicateLinkRecord,
    HeatmapResponse,
    ReviewClusterRequest,
    TrendComparison,
)


class CommunityIntelligenceService:
    """Runs geographic AI strictly isolated per dataset mode (`demo` vs `live`)."""

    def __init__(self, config: CommunityConfig | None = None) -> None:
        self.config = config or CommunityConfig()
        self._demo_records: list[ComplaintRecord] = build_synthetic_demo_complaints()
        self._live_records: list[ComplaintRecord] = []
        self._cluster_reviews: dict[str, dict[str, Any]] = {}
        self._last_runs: list[dict[str, Any]] = []

    def _records_for_dataset(
        self,
        dataset: DatasetMode,
        *,
        window_days: int | None = None,
        category: str | None = None,
        locality: str | None = None,
    ) -> list[ComplaintRecord]:
        base = self._demo_records if dataset == "demo" else self._live_records
        is_sim = dataset == "demo"
        now = datetime.now(UTC)
        cutoff = now - timedelta(days=window_days) if window_days else None
        out: list[ComplaintRecord] = []
        for r in base:
            if r.is_simulated != is_sim:
                continue
            if cutoff and r.created_at < cutoff:
                continue
            if category and category not in r.categories:
                continue
            if locality and (
                not r.locality_name or locality.lower() not in r.locality_name.lower()
            ):
                continue
            out.append(r)
        return out

    def _apply_reviews(self, clusters: list[ComplaintCluster]) -> list[ComplaintCluster]:
        for cl in clusters:
            rev = self._cluster_reviews.get(cl.cluster_id)
            if rev:
                cl.review_status = rev["review_status"]
                cl.review_notes = rev.get("notes")
        return clusters

    def get_clusters(
        self,
        *,
        dataset: DatasetMode,
        window_days: int = 30,
        category: str | None = None,
        locality: str | None = None,
        eps_meters: float | None = None,
        min_samples: int | None = None,
        privacy_min_reports: int | None = None,
        include_member_ids: bool = False,
        include_suppressed: bool = False,
    ) -> tuple[list[ComplaintCluster], list[str], str]:
        recs = self._records_for_dataset(
            dataset, window_days=window_days, category=category, locality=locality
        )
        enforced_min = max(5, privacy_min_reports or self.config.privacy_min_reports)
        clusters, isolated, used_crs = cluster_complaints_dbscan(
            recs,
            eps_meters=eps_meters or self.config.cluster_eps_meters,
            min_samples=min_samples or self.config.cluster_min_samples,
            projected_crs=self.config.projected_crs,
            auto_select_utm_crs=self.config.auto_select_utm_crs,
            algorithm_version=self.config.algorithm_version,
            privacy_min_reports=enforced_min,
            category_filter=category,
            include_member_ids=include_member_ids,
        )
        self._apply_reviews(clusters)
        if not include_suppressed:
            clusters = [cl for cl in clusters if not cl.is_suppressed_for_privacy]
        return clusters, isolated, used_crs

    def get_cluster_by_id(
        self,
        cluster_id: str,
        *,
        dataset: DatasetMode,
        include_member_ids: bool = False,
    ) -> ComplaintCluster | None:
        clusters, _, _ = self.get_clusters(
            dataset=dataset,
            window_days=365,
            include_member_ids=include_member_ids,
            include_suppressed=include_member_ids,
        )
        for cl in clusters:
            if cl.cluster_id == cluster_id:
                return cl
        return None

    def get_heatmap(
        self,
        *,
        dataset: DatasetMode,
        window_days: int = 30,
        category: str | None = None,
        locality: str | None = None,
        privacy_min_reports: int | None = None,
    ) -> HeatmapResponse:
        recs = self._records_for_dataset(dataset, window_days=window_days)
        enforced_min = max(5, privacy_min_reports or self.config.privacy_min_reports)
        return build_aggregated_heatmap(
            recs,
            dataset=dataset,
            cell_size_meters=self.config.heatmap_cell_size_meters,
            privacy_min_reports=enforced_min,
            projected_crs=self.config.projected_crs,
            auto_select_utm_crs=self.config.auto_select_utm_crs,
            category_filter=category,
            locality_filter=locality,
        )

    def get_trends(
        self,
        *,
        dataset: DatasetMode,
        window_days: int = 7,
        category: str | None = None,
        locality: str | None = None,
    ) -> TrendComparison:
        recs = self._records_for_dataset(dataset, category=category, locality=locality)
        return compute_time_series(recs, dataset=dataset, window_days=window_days)

    def get_duplicates(
        self,
        *,
        dataset: DatasetMode,
        window_days: int = 30,
        category: str | None = None,
    ) -> list[DuplicateLinkRecord]:
        recs = self._records_for_dataset(dataset, window_days=window_days, category=category)
        return detect_duplicate_links(recs, config=self.config)

    def get_insights(
        self,
        *,
        dataset: DatasetMode,
        window_days: int = 30,
        category: str | None = None,
    ) -> list[CommunityInsight]:
        clusters, _, _ = self.get_clusters(
            dataset=dataset, window_days=window_days, category=category, include_suppressed=False
        )
        dups = self.get_duplicates(dataset=dataset, window_days=window_days, category=category)
        trends = self.get_trends(
            dataset=dataset, window_days=min(window_days, 30), category=category
        )
        health_signals = assess_cluster_health_signals(clusters)
        return generate_community_insights(
            clusters=clusters,
            duplicate_links=dups,
            trends=trends,
            health_signals=health_signals,
        )

    def get_overview(
        self,
        *,
        dataset: DatasetMode,
        window_days: int = 30,
        category: str | None = None,
    ) -> CommunityOverviewResponse:
        recs = self._records_for_dataset(dataset, window_days=window_days, category=category)
        clusters, _, used_crs = self.get_clusters(
            dataset=dataset,
            window_days=window_days,
            category=category,
            include_suppressed=True,
        )
        visible_clusters = [cl for cl in clusters if not cl.is_suppressed_for_privacy]
        dups = self.get_duplicates(dataset=dataset, window_days=window_days, category=category)
        trends = self.get_trends(
            dataset=dataset, window_days=min(window_days, 30), category=category
        )
        health_signals = assess_cluster_health_signals(visible_clusters)
        return compute_overview(
            dataset=dataset,
            complaints=recs,
            clusters=clusters,
            duplicate_links=dups,
            trends=trends,
            health_signal_count=len(health_signals),
            privacy_min_reports=self.config.privacy_min_reports,
            projected_crs=used_crs,
        )

    def get_department_analytics(
        self,
        *,
        dataset: DatasetMode,
        window_days: int = 30,
    ) -> list[DepartmentAnalyticsItem]:
        recs = self._records_for_dataset(dataset, window_days=window_days)
        clusters, _, _ = self.get_clusters(
            dataset=dataset, window_days=window_days, include_suppressed=False
        )
        return compute_department_analytics(recs, clusters, dataset=dataset)

    def run_analysis(
        self,
        req: AnalyzeCommunityRequest,
        *,
        triggered_by: str,
    ) -> dict[str, Any]:
        clusters, isolated, used_crs = self.get_clusters(
            dataset=req.dataset,
            window_days=req.window_days,
            category=req.category,
            eps_meters=req.eps_meters,
            min_samples=req.min_samples,
            privacy_min_reports=req.privacy_min_reports,
            include_suppressed=True,
        )
        visible = [c for c in clusters if not c.is_suppressed_for_privacy]
        dups = self.get_duplicates(
            dataset=req.dataset, window_days=req.window_days, category=req.category
        )
        trends = self.get_trends(dataset=req.dataset, window_days=min(req.window_days, 30))
        health = assess_cluster_health_signals(visible)
        insights = generate_community_insights(
            clusters=visible,
            duplicate_links=dups,
            trends=trends,
            health_signals=health,
        )
        record = {
            "dataset": req.dataset,
            "is_simulated": req.dataset == "demo",
            "algorithm_version": self.config.algorithm_version,
            "projected_crs": used_crs,
            "window_days": req.window_days,
            "eps_meters": req.eps_meters or self.config.cluster_eps_meters,
            "min_samples": req.min_samples or self.config.cluster_min_samples,
            "privacy_min_reports": max(
                5, req.privacy_min_reports or self.config.privacy_min_reports
            ),
            "cluster_count": len(clusters),
            "visible_cluster_count": len(visible),
            "isolated_count": len(isolated),
            "duplicate_candidate_count": len(dups),
            "insight_count": len(insights),
            "health_signal_count": len(health),
            "triggered_by": triggered_by,
            "completed_at": datetime.now(UTC).isoformat(),
        }
        self._last_runs.append(record)
        return record

    def review_cluster(
        self,
        cluster_id: str,
        req: ReviewClusterRequest,
        *,
        dataset: DatasetMode,
        reviewer_id: str,
    ) -> ComplaintCluster | None:
        cl = self.get_cluster_by_id(cluster_id, dataset=dataset, include_member_ids=True)
        if cl is None:
            return None
        self._cluster_reviews[cluster_id] = {
            "review_status": req.review_status,
            "notes": req.notes,
            "reviewed_by": reviewer_id,
            "reviewed_at": datetime.now(UTC).isoformat(),
        }
        cl.review_status = req.review_status
        cl.review_notes = req.notes
        cl.updated_at = datetime.now(UTC)
        return cl


@lru_cache(maxsize=1)
def get_community_service() -> CommunityIntelligenceService:
    """Singleton dependency factory for FastAPI."""
    return CommunityIntelligenceService()
