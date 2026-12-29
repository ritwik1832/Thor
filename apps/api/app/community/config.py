"""Configurable geospatial, clustering, duplicate & privacy parameters."""

from __future__ import annotations

from dataclasses import dataclass, field


def resolve_utm_epsg(latitude: float, longitude: float) -> int:
    """Resolve the WGS84 UTM EPSG code for a given latitude/longitude.

    Uses standard 6-degree UTM zones:
    - Northern hemisphere: EPSG:32601..32660
    - Southern hemisphere: EPSG:32701..32760

    Note: Andhra Pradesh (~76.8°E–84.8°E, ~12.6°N–19.2°N) predominantly falls in
    UTM Zone 44N (`EPSG:32644`, 78°E–84°E). Locations west of 78°E use Zone 43N
    (`EPSG:32643`) and east of 84°E use Zone 45N (`EPSG:32645`).
    """
    zone = int((longitude + 180.0) // 6.0) + 1
    zone = max(1, min(60, zone))
    return (32600 if latitude >= 0.0 else 32700) + zone


@dataclass(frozen=True)
class CommunityConfig:
    """Explicit, tunable parameters for geographic AI (no hidden magic numbers)."""

    algorithm_version: str = "1.0.0"
    # Default projected metric CRS for central/eastern Andhra Pradesh.
    # Callers analysing other jurisdictions MUST override or enable auto UTM zone.
    projected_crs: str = "EPSG:32644"
    auto_select_utm_crs: bool = True

    # Spatial search & DBSCAN parameters (metric meters in projected CRS — NEVER degrees)
    search_radius_meters: float = 500.0
    cluster_eps_meters: float = 350.0
    cluster_min_samples: int = 3

    # Privacy aggregation safeguard (minimum distinct reports to surface a hotspot/cell)
    privacy_min_reports: int = 5
    heatmap_cell_size_meters: float = 500.0

    # Multi-factor duplicate scoring weights (must sum to 1.0)
    weight_geo: float = 0.30
    weight_category: float = 0.20
    weight_semantic: float = 0.20
    weight_time: float = 0.15
    weight_description: float = 0.15
    duplicate_time_window_hours: float = 168.0  # 7 days
    duplicate_score_threshold: float = 0.62
    related_score_threshold: float = 0.38

    # Trend defaults
    default_window_days: int = 7
    supported_windows_days: tuple[int, ...] = (1, 7, 30)

    # Category normalization map
    category_aliases: dict[str, str] = field(
        default_factory=lambda: {
            "drain": "drainage",
            "drainage_blockage": "drainage",
            "blocked_drainage": "drainage",
            "trash": "garbage",
            "waste": "garbage",
            "garbage_collection": "garbage",
            "sewage_overflow": "sewage",
            "water": "drinking_water",
            "water_supply": "drinking_water",
            "road": "road_damage",
            "pothole": "road_damage",
            "streetlights": "streetlight",
            "streetlight_failure": "streetlight",
            "health": "public_health",
            "mosquito": "stagnant_water",
        }
    )

    def validated_projected_srid(self) -> int:
        if not self.projected_crs.upper().startswith("EPSG:"):
            raise ValueError(f"Unsupported CRS format: {self.projected_crs}")
        srid = int(self.projected_crs.split(":", 1)[1])
        if srid == 4326:
            raise ValueError(
                "EPSG:4326 (lat/lng degrees) is forbidden for meter-based DBSCAN or grid snapping."
            )
        return srid
