"""Explainable community impact summaries (zero fabricated population figures)."""

from __future__ import annotations

from app.community.schemas import ComplaintCluster


def estimate_cluster_impact(cluster: ComplaintCluster) -> str:
    """Summarize observed report scope without inventing affected population counts."""
    span_days = max(
        1, int((cluster.period_end - cluster.period_start).total_seconds() // 86400) + 1
    )
    return (
        f"Based strictly on {cluster.distinct_report_count} distinct report(s) "
        f"({cluster.complaint_count} total complaint record(s)) over {span_days} day(s) "
        f"within ~{int(round(cluster.extent_radius_meters))}m in {cluster.locality_label}. "
        "Affected population count is not estimated without verified census denominators."
    )
