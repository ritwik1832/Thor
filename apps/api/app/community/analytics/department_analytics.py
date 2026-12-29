"""Department-wise distribution & recommended investigation priorities."""

from __future__ import annotations

from collections import Counter, defaultdict

from app.agents.jurisdiction_agent import PROVISIONAL_DEPT_BY_CATEGORY
from app.community.schemas import (
    ComplaintCluster,
    ComplaintRecord,
    DatasetMode,
    DepartmentAnalyticsItem,
)

_DEPT_NAMES: dict[int, str] = {
    10: "Municipal Administration & Urban Development",
    12: "Panchayat Raj & Rural Development",
    25: "Health, Medical & Family Welfare",
}


def compute_department_analytics(
    complaints: list[ComplaintRecord],
    clusters: list[ComplaintCluster],
    *,
    dataset: DatasetMode,
) -> list[DepartmentAnalyticsItem]:
    """Aggregate department-level workload & investigation priority recommendations."""
    is_sim = dataset == "demo"
    scoped = [c for c in complaints if c.is_simulated == is_sim]

    by_dept_total: Counter[int] = Counter()
    by_dept_unresolved: Counter[int] = Counter()
    by_dept_cats: dict[int, Counter[str]] = defaultdict(Counter)
    by_dept_hotspots: Counter[int] = Counter()
    by_dept_health: Counter[int] = Counter()

    for c in scoped:
        dept = c.department_code
        if dept is None:
            first_cat = c.categories[0] if c.categories else "general_civic"
            dept = PROVISIONAL_DEPT_BY_CATEGORY.get(first_cat, (12, ""))[0]
        by_dept_total[dept] += 1
        if c.status not in ("resolved", "closed", "rejected"):
            by_dept_unresolved[dept] += 1
        for cat in c.categories or ["general_civic"]:
            by_dept_cats[dept][cat] += 1

    for cl in clusters:
        if cl.is_suppressed_for_privacy:
            continue
        dept = PROVISIONAL_DEPT_BY_CATEGORY.get(cl.category, (12, ""))[0]
        by_dept_hotspots[dept] += 1
        if cl.has_health_risk_signal:
            by_dept_health[dept] += 1

    items: list[DepartmentAnalyticsItem] = []
    for dept_code in sorted(by_dept_total.keys()):
        total = by_dept_total[dept_code]
        unresolved = by_dept_unresolved[dept_code]
        hotspots = by_dept_hotspots[dept_code]
        health = by_dept_health[dept_code]
        if health > 0 and unresolved >= 5 or hotspots >= 2 or unresolved >= 8:
            prio = "high"
        elif hotspots >= 1 or unresolved >= 4:
            prio = "medium"
        else:
            prio = "low"
        items.append(
            DepartmentAnalyticsItem(
                department_code=dept_code,
                department_name=_DEPT_NAMES.get(dept_code, f"Department {dept_code}"),
                total_reports=total,
                unresolved_reports=unresolved,
                hotspot_count=hotspots,
                health_signal_count=health,
                categories=dict(by_dept_cats[dept_code]),
                recommended_priority=prio,  # type: ignore[arg-type]
                is_simulated=is_sim,
            )
        )
    return items
