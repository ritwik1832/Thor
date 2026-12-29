"""WGS84 <-> UTM metric projection, PostGIS query builders & nearby spatial search.

Uses Snyder's ellipsoidal Transverse Mercator equations (WGS84) so meter-based
DBSCAN and grid-snapping ALWAYS operate in projected metric coordinates — never
on raw EPSG:4326 latitude/longitude degrees.
"""

from __future__ import annotations

import math
from datetime import datetime

from app.community.config import resolve_utm_epsg
from app.community.schemas import ComplaintRecord, NearbyComplaintMatch

# WGS84 ellipsoid constants
_WGS84_A = 6_378_137.0
_WGS84_F = 1.0 / 298.257223563
_WGS84_E2 = _WGS84_F * (2.0 - _WGS84_F)
_WGS84_EP2 = _WGS84_E2 / (1.0 - _WGS84_E2)
_UTM_K0 = 0.9996


def _parse_utm_zone(projected_crs: str) -> tuple[int, bool]:
    crs = projected_crs.upper().strip()
    if not crs.startswith("EPSG:"):
        raise ValueError(f"Unsupported projected CRS '{projected_crs}'.")
    srid = int(crs.split(":", 1)[1])
    if 32601 <= srid <= 32660:
        return srid - 32600, True
    if 32701 <= srid <= 32760:
        return srid - 32700, False
    raise ValueError(
        f"CRS '{projected_crs}' is not a WGS84 UTM metric zone (expected EPSG:32601-32660 or "
        "EPSG:32701-32760). EPSG:4326 degrees are forbidden for metric clustering."
    )


def project_wgs84_to_utm(
    latitude: float, longitude: float, projected_crs: str
) -> tuple[float, float]:
    """Forward project WGS84 (lat, lng) into metric (easting, northing) in meters."""
    zone, is_north = _parse_utm_zone(projected_crs)
    lat_rad = math.radians(latitude)
    lon_rad = math.radians(longitude)
    lon0_rad = math.radians((zone - 1) * 6 - 180 + 3)

    sin_lat = math.sin(lat_rad)
    cos_lat = math.cos(lat_rad)
    tan_lat = math.tan(lat_rad)

    n = _WGS84_A / math.sqrt(1.0 - _WGS84_E2 * sin_lat * sin_lat)
    t = tan_lat * tan_lat
    c = _WGS84_EP2 * cos_lat * cos_lat
    a_val = cos_lat * (lon_rad - lon0_rad)

    e2 = _WGS84_E2
    e4 = e2 * e2
    e6 = e4 * e2
    m = _WGS84_A * (
        (1.0 - e2 / 4.0 - 3.0 * e4 / 64.0 - 5.0 * e6 / 256.0) * lat_rad
        - (3.0 * e2 / 8.0 + 3.0 * e4 / 32.0 + 45.0 * e6 / 1024.0) * math.sin(2.0 * lat_rad)
        + (15.0 * e4 / 256.0 + 45.0 * e6 / 1024.0) * math.sin(4.0 * lat_rad)
        - (35.0 * e6 / 3072.0) * math.sin(6.0 * lat_rad)
    )

    easting = 500_000.0 + _UTM_K0 * n * (
        a_val
        + (1.0 - t + c) * (a_val**3) / 6.0
        + (5.0 - 18.0 * t + t * t + 72.0 * c - 58.0 * _WGS84_EP2) * (a_val**5) / 120.0
    )
    northing = _UTM_K0 * (
        m
        + n
        * tan_lat
        * (
            (a_val**2) / 2.0
            + (5.0 - t + 9.0 * c + 4.0 * c * c) * (a_val**4) / 24.0
            + (61.0 - 58.0 * t + t * t + 600.0 * c - 330.0 * _WGS84_EP2) * (a_val**6) / 720.0
        )
    )
    if not is_north:
        northing += 10_000_000.0
    return easting, northing


def unproject_utm_to_wgs84(
    easting: float, northing: float, projected_crs: str
) -> tuple[float, float]:
    """Inverse project metric UTM (easting, northing) back to WGS84 (lat, lng)."""
    zone, is_north = _parse_utm_zone(projected_crs)
    x = easting - 500_000.0
    y = northing if is_north else northing - 10_000_000.0
    lon0_rad = math.radians((zone - 1) * 6 - 180 + 3)

    e2 = _WGS84_E2
    e4 = e2 * e2
    e6 = e4 * e2
    e1 = (1.0 - math.sqrt(1.0 - e2)) / (1.0 + math.sqrt(1.0 - e2))

    m = y / _UTM_K0
    mu = m / (_WGS84_A * (1.0 - e2 / 4.0 - 3.0 * e4 / 64.0 - 5.0 * e6 / 256.0))
    phi1 = (
        mu
        + (3.0 * e1 / 2.0 - 27.0 * (e1**3) / 32.0) * math.sin(2.0 * mu)
        + (21.0 * (e1**2) / 16.0 - 55.0 * (e1**4) / 32.0) * math.sin(4.0 * mu)
        + (151.0 * (e1**3) / 96.0) * math.sin(6.0 * mu)
        + (1097.0 * (e1**4) / 512.0) * math.sin(8.0 * mu)
    )

    sin_p = math.sin(phi1)
    cos_p = math.cos(phi1)
    tan_p = math.tan(phi1)
    n1 = _WGS84_A / math.sqrt(1.0 - e2 * sin_p * sin_p)
    t1 = tan_p * tan_p
    c1 = _WGS84_EP2 * cos_p * cos_p
    r1 = _WGS84_A * (1.0 - e2) / ((1.0 - e2 * sin_p * sin_p) ** 1.5)
    d = x / (n1 * _UTM_K0)

    lat = phi1 - (n1 * tan_p / r1) * (
        (d**2) / 2.0
        - (5.0 + 3.0 * t1 + 10.0 * c1 - 4.0 * c1 * c1 - 9.0 * _WGS84_EP2) * (d**4) / 24.0
        + (61.0 + 90.0 * t1 + 298.0 * c1 + 45.0 * t1 * t1 - 252.0 * _WGS84_EP2 - 3.0 * c1 * c1)
        * (d**6)
        / 720.0
    )
    lon = (
        lon0_rad
        + (
            d
            - (1.0 + 2.0 * t1 + c1) * (d**3) / 6.0
            + (5.0 - 2.0 * c1 + 28.0 * t1 - 3.0 * c1 * c1 + 8.0 * _WGS84_EP2 + 24.0 * t1 * t1)
            * (d**5)
            / 120.0
        )
        / cos_p
    )
    return math.degrees(lat), math.degrees(lon)


def haversine_meters(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance in meters between two WGS84 points."""
    r = 6_371_008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def select_crs_for_records(
    records: list[ComplaintRecord],
    default_crs: str = "EPSG:32644",
    auto_select: bool = True,
) -> str:
    """Select an appropriate metric UTM CRS from centroid of valid coordinates."""
    if not auto_select:
        _parse_utm_zone(default_crs)
        return default_crs
    pts = [
        (r.latitude, r.longitude)
        for r in records
        if r.latitude is not None and r.longitude is not None
    ]
    if not pts:
        return default_crs
    mean_lat = sum(p[0] for p in pts) / len(pts)
    mean_lng = sum(p[1] for p in pts) / len(pts)
    return f"EPSG:{resolve_utm_epsg(mean_lat, mean_lng)}"


def find_nearby_complaints(
    *,
    latitude: float,
    longitude: float,
    complaints: list[ComplaintRecord],
    radius_meters: float = 500.0,
    category: str | None = None,
    since: datetime | None = None,
    is_simulated: bool | None = None,
    limit: int = 50,
    exclude_id: str | None = None,
) -> list[NearbyComplaintMatch]:
    """In-memory equivalent of PostGIS `public.find_nearby_complaints_metric`."""
    matches: list[NearbyComplaintMatch] = []
    for c in complaints:
        if exclude_id and c.id == exclude_id:
            continue
        if is_simulated is not None and c.is_simulated != is_simulated:
            continue
        if c.latitude is None or c.longitude is None:
            continue
        if c.location_precision == "LOCATION_UNVERIFIED":
            continue
        if category and category not in c.categories:
            continue
        if since and c.created_at < since:
            continue
        dist = haversine_meters(latitude, longitude, c.latitude, c.longitude)
        if dist <= radius_meters:
            matches.append(
                NearbyComplaintMatch(
                    complaint_id=c.id,
                    reference_code=c.reference_code,
                    distance_meters=round(dist, 2),
                    categories=list(c.categories),
                    location_precision=c.location_precision,
                    status=c.status,
                    created_at=c.created_at,
                    is_simulated=c.is_simulated,
                )
            )
    matches.sort(key=lambda m: m.distance_meters)
    return matches[: max(1, min(limit, 200))]


def build_postgis_nearby_sql() -> str:
    """Return parameterized PostGIS SQL using GiST-indexed ST_DWithin & ST_Distance."""
    return (
        "SELECT complaint_id, reference_code, distance_meters, categories, "
        "location_precision, status, created_at "
        "FROM public.find_nearby_complaints_metric("
        "p_lat := %(lat)s, p_lng := %(lng)s, p_radius_meters := %(radius_m)s, "
        "p_is_simulated := %(is_simulated)s, p_category := %(category)s, "
        "p_since := %(since)s, p_limit := %(limit)s);"
    )


def build_postgis_jurisdiction_sql() -> str:
    """Return parameterized PostGIS SQL using ST_Contains / ST_Within."""
    return (
        "SELECT jurisdiction_id, code, name_en, classification, level, is_synthetic "
        "FROM public.resolve_verified_jurisdiction("
        "p_lat := %(lat)s, p_lng := %(lng)s, p_location_precision := %(precision)s);"
    )
