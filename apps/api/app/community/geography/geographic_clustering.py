"""Reproducible metric DBSCAN clustering for civic complaints.

Key guarantees:
- ALWAYS projects WGS84 coordinates to a metric UTM CRS before computing distances.
- Refuses EPSG:4326 degree coordinates for meter-based eps thresholds.
- Supports category-specific clustering (never blindly merges unrelated issues).
- Produces reproducible/versioned cluster IDs hashed from algorithm parameters & members.
- Marks clusters below `privacy_min_reports` as `is_suppressed_for_privacy = True`.
"""

from __future__ import annotations

import hashlib
import math
from collections import defaultdict
from datetime import UTC, datetime

from app.community.geography.spatial_queries import (
    project_wgs84_to_utm,
    select_crs_for_records,
    unproject_utm_to_wgs84,
)
from app.community.schemas import ComplaintCluster, ComplaintRecord

_HEALTH_SIGNAL_CATS = frozenset(
    {"stagnant_water", "sewage", "drainage", "sanitation", "public_health"}
)


def _dbscan_projected(
    points: list[tuple[float, float]],
    eps_meters: float,
    min_samples: int,
) -> list[int]:
    """Exact DBSCAN on 2D projected metric coordinates (easting, northing in meters).

    Returns cluster labels: `-1` for noise/isolated points, `0..K-1` for clusters.
    """
    n = len(points)
    if n == 0:
        return []
    eps_sq = eps_meters * eps_meters

    def region_query(idx: int) -> list[int]:
        px, py = points[idx]
        neighbors: list[int] = []
        for j in range(n):
            dx = px - points[j][0]
            dy = py - points[j][1]
            if (dx * dx + dy * dy) <= eps_sq:
                neighbors.append(j)
        return neighbors

    labels = [-1] * n
    visited = [False] * n
    cluster_id = 0

    for i in range(n):
        if visited[i]:
            continue
        visited[i] = True
        neighbors = region_query(i)
        if len(neighbors) < min_samples:
            continue
        labels[i] = cluster_id
        queue = [nb for nb in neighbors if nb != i]
        in_queue = set(queue)
        pos = 0
        while pos < len(queue):
            curr = queue[pos]
            pos += 1
            if not visited[curr]:
                visited[curr] = True
                curr_neighbors = region_query(curr)
                if len(curr_neighbors) >= min_samples:
                    for nb in curr_neighbors:
                        if nb not in in_queue:
                            queue.append(nb)
                            in_queue.add(nb)
            if labels[curr] == -1:
                labels[curr] = cluster_id
        cluster_id += 1

    return labels


def _cluster_key(
    *,
    algorithm_version: str,
    projected_crs: str,
    eps_meters: float,
    min_samples: int,
    category: str,
    is_simulated: bool,
    member_ids: list[str],
) -> str:
    payload = "|".join(
        [
            algorithm_version,
            projected_crs,
            f"{eps_meters:.1f}",
            str(min_samples),
            category,
            "sim" if is_simulated else "live",
            ",".join(sorted(member_ids)),
        ]
    )
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12].upper()
    prefix = "SIM" if is_simulated else "CLU"
    return f"{prefix}-{category[:4].upper()}-{digest}"


def cluster_complaints_dbscan(
    complaints: list[ComplaintRecord],
    *,
    eps_meters: float = 350.0,
    min_samples: int = 3,
    projected_crs: str = "EPSG:32644",
    auto_select_utm_crs: bool = True,
    algorithm_version: str = "1.0.0",
    privacy_min_reports: int = 5,
    category_filter: str | None = None,
    include_member_ids: bool = False,
) -> tuple[list[ComplaintCluster], list[str], str]:
    """Run category-specific projected metric DBSCAN clustering.

    Returns `(clusters, isolated_complaint_ids, used_projected_crs)`.
    """
    if eps_meters <= 0:
        raise ValueError("eps_meters must be positive.")
    if min_samples < 2:
        raise ValueError("min_samples must be at least 2.")

    # Never mix simulated and real complaints in one clustering pass
    sim_flags = {c.is_simulated for c in complaints}
    if len(sim_flags) > 1:
        raise ValueError("Cannot mix simulated and live complaints in a single clustering run.")

    used_crs = select_crs_for_records(
        complaints, default_crs=projected_crs, auto_select=auto_select_utm_crs
    )
    # Fail loudly if someone passes EPSG:4326
    if used_crs.upper().endswith(":4326"):
        raise ValueError("EPSG:4326 cannot be used for meter-based DBSCAN clustering.")

    by_category: dict[str, list[tuple[ComplaintRecord, tuple[float, float]]]] = defaultdict(list)
    missing_or_unverified: set[str] = set()

    for c in complaints:
        if (
            c.latitude is None
            or c.longitude is None
            or c.location_precision == "LOCATION_UNVERIFIED"
        ):
            missing_or_unverified.add(c.id)
            continue
        proj = project_wgs84_to_utm(c.latitude, c.longitude, used_crs)
        cats = list(dict.fromkeys(c.categories)) or ["general_civic"]
        for cat in cats:
            if category_filter and cat != category_filter:
                continue
            by_category[cat].append((c, proj))

    now = datetime.now(UTC)
    clusters: list[ComplaintCluster] = []
    clustered_ids: set[str] = set()

    for cat in sorted(by_category):
        items = by_category[cat]
        pts = [p for _, p in items]
        labels = _dbscan_projected(pts, eps_meters=eps_meters, min_samples=min_samples)

        grouped: dict[int, list[tuple[ComplaintRecord, tuple[float, float]]]] = defaultdict(list)
        for item, lbl in zip(items, labels, strict=True):
            if lbl >= 0:
                grouped[lbl].append(item)
                clustered_ids.add(item[0].id)

        for members in grouped.values():
            recs = [m[0] for m in members]
            coords = [m[1] for m in members]
            cx = sum(p[0] for p in coords) / len(coords)
            cy = sum(p[1] for p in coords) / len(coords)
            centroid_lat, centroid_lng = unproject_utm_to_wgs84(cx, cy, used_crs)
            extent_m = max(math.hypot(p[0] - cx, p[1] - cy) for p in coords)

            member_ids = sorted({r.id for r in recs})
            is_sim = recs[0].is_simulated
            distinct_reporters = len({r.citizen_id or r.id for r in recs})
            suppressed = distinct_reporters < privacy_min_reports

            localities = [r.locality_name for r in recs if r.locality_name]
            locality_label = (
                max(set(localities), key=localities.count) if localities else "Unspecified locality"
            )

            timestamps = [r.created_at for r in recs]
            period_start, period_end = min(timestamps), max(timestamps)
            span_days = (period_end - period_start).total_seconds() / 86400.0
            has_unresolved = any(r.status not in ("resolved", "closed", "rejected") for r in recs)
            is_recurring = span_days >= 2.0 or (len(recs) >= 4 and has_unresolved)

            verified_count = sum(
                1 for r in recs if r.location_precision in ("GPS_VERIFIED", "ADDRESS_CONFIRMED")
            )
            precision_ratio = verified_count / len(recs)
            density_factor = min(1.0, len(recs) / max(1, privacy_min_reports + 2))
            confidence = round(
                min(0.95, 0.35 + (0.35 * precision_ratio) + (0.25 * density_factor)), 3
            )

            key = _cluster_key(
                algorithm_version=algorithm_version,
                projected_crs=used_crs,
                eps_meters=eps_meters,
                min_samples=min_samples,
                category=cat,
                is_simulated=is_sim,
                member_ids=member_ids,
            )

            clusters.append(
                ComplaintCluster(
                    cluster_id=key,
                    algorithm_version=algorithm_version,
                    projected_crs=used_crs,
                    eps_meters=eps_meters,
                    min_samples=min_samples,
                    category=cat,
                    locality_label=locality_label,
                    complaint_count=len(member_ids),
                    distinct_report_count=distinct_reporters,
                    centroid_lat=None if suppressed else round(centroid_lat, 4),
                    centroid_lng=None if suppressed else round(centroid_lng, 4),
                    extent_radius_meters=round(extent_m, 1),
                    period_start=period_start,
                    period_end=period_end,
                    confidence=confidence,
                    is_recurring=is_recurring,
                    has_health_risk_signal=(cat in _HEALTH_SIGNAL_CATS),
                    is_suppressed_for_privacy=suppressed,
                    privacy_note=(
                        f"Suppressed from public map: fewer than {privacy_min_reports} "
                        "distinct reports."
                        if suppressed
                        else "Aggregated centroid rounded (~11m grid) to protect private locations."
                    ),
                    is_simulated=is_sim,
                    created_at=now,
                    updated_at=now,
                    member_complaint_ids=member_ids if include_member_ids else [],
                )
            )

    clusters.sort(key=lambda cl: (cl.is_suppressed_for_privacy, -cl.complaint_count, cl.cluster_id))
    isolated_ids = sorted(
        {
            c.id
            for c in complaints
            if c.id not in clustered_ids and c.id not in missing_or_unverified
        }
    )
    return clusters, isolated_ids, used_crs
