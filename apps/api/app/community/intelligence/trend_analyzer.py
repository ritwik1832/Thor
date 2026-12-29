"""Temporal trend analysis using equivalent-length period comparisons.

Avoids comparing unequal windows and never computes population-level incident
rates without verified population denominators.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta

from app.community.schemas import (
    ComplaintRecord,
    DatasetMode,
    TimeSeriesPoint,
    TrendComparison,
)


def _bucket_series(
    complaints: list[ComplaintRecord],
    *,
    anchor: datetime,
    bucket_days: int,
    num_buckets: int,
    label_prefix: str,
) -> list[TimeSeriesPoint]:
    points: list[TimeSeriesPoint] = []
    for offset in range(num_buckets - 1, -1, -1):
        end = anchor - timedelta(days=offset * bucket_days)
        start = end - timedelta(days=bucket_days)
        cat_counts: Counter[str] = Counter()
        count = 0
        for c in complaints:
            if start < c.created_at <= end:
                count += 1
                for cat in c.categories or ["general_civic"]:
                    cat_counts[cat] += 1
        label = (
            start.strftime("%b %d") if bucket_days == 1 else f"{label_prefix}{num_buckets - offset}"
        )
        points.append(
            TimeSeriesPoint(
                bucket_label=label,
                period_start=start,
                count=count,
                category_counts=dict(cat_counts),
            )
        )
    return points


def analyze_trends(
    complaints: list[ComplaintRecord],
    *,
    dataset: DatasetMode,
    window_days: int = 7,
    now: datetime | None = None,
) -> TrendComparison:
    """Compare equivalent `[now - window, now]` vs `[now - 2*window, now - window]`."""
    anchor = now or datetime.now(UTC)
    is_sim = dataset == "demo"
    scoped = [c for c in complaints if c.is_simulated == is_sim]

    curr_start = anchor - timedelta(days=window_days)
    prev_start = curr_start - timedelta(days=window_days)

    curr_items = [c for c in scoped if curr_start < c.created_at <= anchor]
    prev_items = [c for c in scoped if prev_start < c.created_at <= curr_start]

    curr_n = len(curr_items)
    prev_n = len(prev_items)
    delta = curr_n - prev_n

    if prev_n == 0:
        pct_change = None
        direction = "insufficient_baseline" if curr_n > 0 else "stable"
    else:
        pct_change = round(((curr_n - prev_n) / prev_n) * 100.0, 1)
        if pct_change >= 10.0:
            direction = "increasing"
        elif pct_change <= -10.0:
            direction = "decreasing"
        else:
            direction = "stable"

    cat_dist: Counter[str] = Counter()
    for c in curr_items:
        for cat in c.categories or ["general_civic"]:
            cat_dist[cat] += 1

    # Recurring issues: same (locality, category) appearing in BOTH windows OR >= 3 unresolved
    by_loc_cat_curr: dict[tuple[str, str], list[ComplaintRecord]] = defaultdict(list)
    by_loc_cat_prev: dict[tuple[str, str], list[ComplaintRecord]] = defaultdict(list)
    for c in curr_items:
        loc = c.locality_name or "Unspecified locality"
        for cat in c.categories or ["general_civic"]:
            by_loc_cat_curr[(loc, cat)].append(c)
    for c in prev_items:
        loc = c.locality_name or "Unspecified locality"
        for cat in c.categories or ["general_civic"]:
            by_loc_cat_prev[(loc, cat)].append(c)

    recurring: list[dict] = []
    for (loc, cat), items in sorted(by_loc_cat_curr.items()):
        prev_count = len(by_loc_cat_prev.get((loc, cat), []))
        unresolved = sum(1 for r in items if r.status not in ("resolved", "closed", "rejected"))
        if prev_count > 0 or (len(items) >= 3 and unresolved >= 2):
            recurring.append(
                {
                    "locality": loc,
                    "category": cat,
                    "current_window_count": len(items),
                    "previous_window_count": prev_count,
                    "unresolved_count": unresolved,
                    "reason": (
                        "Reported in consecutive equivalent periods."
                        if prev_count > 0
                        else "Multiple unresolved reports within current window."
                    ),
                }
            )

    persistent_unresolved = sum(
        1
        for c in scoped
        if c.status not in ("resolved", "closed", "rejected") and (anchor - c.created_at).days >= 7
    )

    completeness = (
        f"Compared equal {window_days}-day periods ({curr_n} current vs {prev_n} prior). "
        "Population-level incidence rates are omitted because verified population denominators "
        "are not available."
    )

    return TrendComparison(
        dataset=dataset,
        is_simulated=is_sim,
        window_days=window_days,
        current_period_start=curr_start,
        current_period_end=anchor,
        previous_period_start=prev_start,
        previous_period_end=curr_start,
        current_count=curr_n,
        previous_count=prev_n,
        delta_count=delta,
        percent_change=pct_change,
        trend_direction=direction,  # type: ignore[arg-type]
        observation_count=curr_n + prev_n,
        completeness_note=completeness,
        series_daily=_bucket_series(
            scoped, anchor=anchor, bucket_days=1, num_buckets=7, label_prefix="D"
        ),
        series_weekly=_bucket_series(
            scoped, anchor=anchor, bucket_days=7, num_buckets=4, label_prefix="W"
        ),
        series_monthly=_bucket_series(
            scoped, anchor=anchor, bucket_days=30, num_buckets=3, label_prefix="M"
        ),
        category_distribution=dict(cat_dist),
        recurring_issues=recurring,
        persistent_unresolved_count=persistent_unresolved,
    )
