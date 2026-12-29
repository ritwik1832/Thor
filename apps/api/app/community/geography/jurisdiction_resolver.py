"""Deterministic jurisdiction resolver — never fabricates administrative boundaries.

Uses PostGIS `ST_Contains` / `ST_Within` in production via SQL function
`public.resolve_verified_jurisdiction`. When boundary polygons are injected in
tests, executes an exact ray-casting point-in-polygon check. If no verified
boundaries exist, reports `boundary_unavailable` honestly.
"""

from __future__ import annotations

from app.community.schemas import (
    JurisdictionBoundaryPolygon,
    JurisdictionResolution,
    LocationPrecision,
)


def _point_in_ring(lng: float, lat: float, ring: list[tuple[float, float]]) -> bool:
    """Ray-casting point-in-polygon test on (longitude, latitude) vertices."""
    if len(ring) < 3:
        return False
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i]
        xj, yj = ring[j]
        # Check boundary inclusion with small epsilon
        if _on_segment(lng, lat, xi, yi, xj, yj):
            return True
        intersects = ((yi > lat) != (yj > lat)) and (
            lng < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-18) + xi
        )
        if intersects:
            inside = not inside
        j = i
    return inside


def _on_segment(
    px: float, py: float, x1: float, y1: float, x2: float, y2: float, eps: float = 1e-9
) -> bool:
    cross = abs((py - y1) * (x2 - x1) - (px - x1) * (y2 - y1))
    if cross > eps:
        return False
    return (min(x1, x2) - eps <= px <= max(x1, x2) + eps) and (
        min(y1, y2) - eps <= py <= max(y1, y2) + eps
    )


def resolve_jurisdiction(
    *,
    latitude: float | None,
    longitude: float | None,
    location_precision: LocationPrecision,
    boundaries: list[JurisdictionBoundaryPolygon] | None = None,
) -> JurisdictionResolution:
    """Resolve jurisdiction only from verified precision points & explicit polygons."""
    if (
        latitude is None
        or longitude is None
        or location_precision not in ("GPS_VERIFIED", "ADDRESS_CONFIRMED")
    ):
        return JurisdictionResolution(
            resolved=False,
            classification="unknown",
            status="unverified_location_precision",
            explanation=(
                "Exact jurisdiction lookup requires GPS_VERIFIED or ADDRESS_CONFIRMED coordinates. "
                "Jurisdiction remains unverified."
            ),
        )

    if not boundaries:
        return JurisdictionResolution(
            resolved=False,
            classification="unknown",
            status="boundary_unavailable",
            explanation=(
                "No official administrative boundary dataset is configured for this area. "
                "Boundaries are never fabricated."
            ),
        )

    for poly in boundaries:
        if _point_in_ring(longitude, latitude, poly.outer_ring):
            return JurisdictionResolution(
                resolved=True,
                jurisdiction_id=poly.id,
                code=poly.code,
                name_en=poly.name_en,
                classification=poly.classification,
                is_verified_official=poly.is_verified_official,
                is_synthetic=poly.is_synthetic,
                status=(
                    "verified_boundary_match"
                    if poly.is_verified_official and not poly.is_synthetic
                    else "synthetic_boundary_match"
                ),
                explanation=(
                    f"Matched {'verified official' if poly.is_verified_official else 'synthetic'} "
                    f"boundary '{poly.name_en}' ({poly.code})."
                ),
            )

    return JurisdictionResolution(
        resolved=False,
        classification="unknown",
        status="no_matching_polygon",
        explanation="No configured jurisdiction boundary polygon contains these coordinates.",
    )
