"""Time-series helper delegating to equivalent-period trend analyzer."""

from __future__ import annotations

from datetime import datetime

from app.community.intelligence.trend_analyzer import analyze_trends
from app.community.schemas import ComplaintRecord, DatasetMode, TrendComparison


def compute_time_series(
    complaints: list[ComplaintRecord],
    *,
    dataset: DatasetMode,
    window_days: int = 7,
    now: datetime | None = None,
) -> TrendComparison:
    """Return daily, weekly, and monthly buckets with equal-period comparison."""
    return analyze_trends(complaints, dataset=dataset, window_days=window_days, now=now)
