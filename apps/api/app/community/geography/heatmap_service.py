"""Privacy-preserving aggregated geographic heatmap generator.

Privacy guarantees:
- Snaps points to a fixed metric grid cell in projected UTM coordinates.
- Suppresses EVERY cell whose distinct report count is below `privacy_min_reports`
  (default 5).
- Emits ONLY aggregated counts & coarse cell centroids — never citizen names,
  phones, addresses, complaint IDs, transcripts, or exact GPS coordinates.
"""

from __future__ import annotations

import hashlib
from collections import Counter, defaultdict

from app.community.geography.spatial_queries import (
    project_wgs84_to_utm,
    select_crs_for_records,
    unproject_utm_to_wgs84,
)
from app.community.schemas import ComplaintRecord, DatasetMode, HeatmapCell, HeatmapResponse

_HEALTH_SIGNAL_CATS = frozenset(
    {"stagnant_water", "sewage", "drainage", "sanitation", "public_health"}
)
_DEMO_BANNER = (
    "SIMULATED DEMO DATA — Synthetic Andhra Pradesh demonstration records, "
    "not live citizen reports."
)


def build_aggregated_heatmap(
    complaints: list[ComplaintRecord],
    *,
    dataset: DatasetMode,
    cell_size_meters: float = 500.0,
    privacy_min_reports: int = 5,
    projected_crs: str = "EPSG:32644",
    auto_select_utm_crs: bool = True,
    category_filter: str | None = None,
    locality_filter: str | None = None,
) -> HeatmapResponse:
    """Aggregate complaint locations into privacy-suppressed metric grid cells."""
    enforced_min = max(5, privacy_min_reports)
    is_sim = dataset == "demo"
    scoped = [
        c
        for c in complaints
        if c.is_simulated == is_sim
        and c.latitude is not None
        and c.longitude is not None
        and c.location_precision != "LOCATION_UNVERIFIED"
        and (not category_filter or category_filter in c.categories)
        and (
            not locality_filter
            or (c.locality_name and locality_filter.lower() in c.locality_name.lower())
        )
    ]

    used_crs = select_crs_for_records(
        scoped, default_crs=projected_crs, auto_select=auto_select_utm_crs
    )
    bins: dict[tuple[int, int], list[ComplaintRecord]] = defaultdict(list)

    for c in scoped:
        assert c.latitude is not None and c.longitude is not None
        east, north = project_wgs84_to_utm(c.latitude, c.longitude, used_crs)
        gx = int(east // cell_size_meters)
        gy = int(north // cell_size_meters)
        bins[(gx, gy)].append(c)

    cells: list[HeatmapCell] = []
    suppressed_cells = 0
    suppressed_reports = 0

    for (gx, gy), items in sorted(bins.items()):
        distinct_reporters = len({r.citizen_id or r.id for r in items})
        if distinct_reporters < enforced_min:
            suppressed_cells += 1
            suppressed_reports += len(items)
            continue

        cx = (gx + 0.5) * cell_size_meters
        cy = (gy + 0.5) * cell_size_meters
        center_lat, center_lng = unproject_utm_to_wgs84(cx, cy, used_crs)

        cat_counts: Counter[str] = Counter()
        for r in items:
            for cat in r.categories or ["general_civic"]:
                cat_counts[cat] += 1
        primary_cat = cat_counts.most_common(1)[0][0]
        localities = [r.locality_name for r in items if r.locality_name]
        locality_label = (
            max(set(localities), key=localities.count) if localities else "Aggregated area"
        )
        cell_hash = hashlib.sha256(
            f"{used_crs}:{cell_size_meters}:{gx}:{gy}:{dataset}".encode()
        ).hexdigest()[:10]

        cells.append(
            HeatmapCell(
                cell_id=f"CELL-{cell_hash.upper()}",
                center_lat=round(center_lat, 4),
                center_lng=round(center_lng, 4),
                radius_meters=round(cell_size_meters * 0.5, 1),
                report_count=len(items),
                distinct_report_count=distinct_reporters,
                primary_category=primary_cat,
                category_counts=dict(cat_counts),
                has_health_risk_signal=any(cat in _HEALTH_SIGNAL_CATS for cat in cat_counts),
                locality_label=locality_label,
                is_simulated=is_sim,
            )
        )

    cells.sort(key=lambda cell: cell.report_count, reverse=True)
    return HeatmapResponse(
        dataset=dataset,
        is_simulated=is_sim,
        demo_banner=_DEMO_BANNER if is_sim else None,
        projected_crs=used_crs,
        cell_size_meters=cell_size_meters,
        privacy_min_reports=enforced_min,
        suppressed_cell_count=suppressed_cells,
        suppressed_report_count=suppressed_reports,
        cells=cells,
        caveat=(
            f"Areas with fewer than {enforced_min} distinct reports are suppressed "
            "to protect citizen privacy. No exact private GPS coordinates are returned."
        ),
    )
