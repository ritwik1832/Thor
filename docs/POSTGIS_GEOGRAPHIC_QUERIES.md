# PostGIS Geographic Queries & CRS Strategy

## Why Projected Metric CRS Is Mandatory
Meter-based operations (`DBSCAN eps`, `ST_SnapToGrid` cell sizes) **must never** run directly on raw `EPSG:4326` longitude/latitude degrees because 1° of longitude shrinks with `cos(latitude)`.

- **Default projected CRS:** `EPSG:32644` (WGS84 / UTM Zone 44N, 78°E–84°E), covering central and eastern Andhra Pradesh.
- **Dynamic zone selection:** `resolve_utm_epsg(lat, lng)` automatically selects the appropriate 6° UTM zone (`EPSG:326xx` North / `EPSG:327xx` South) for any future deployment location.
- **Validation guard:** `CommunityConfig.validated_projected_srid()` and `project_wgs84_to_utm()` explicitly raise `ValueError` if `EPSG:4326` is passed.

## Database SQL Functions (Migration 000900)
1. `public.find_nearby_complaints_metric(p_lat, p_lng, p_radius_meters, p_is_simulated, p_category, p_since, p_limit)`
   - Uses `ST_DWithin` and `ST_Distance` on `::extensions.geography` (metric meters).
   - Filters `location_precision` to exclude `LOCATION_UNVERIFIED` rows.
   - Enforces `c.is_simulated = p_is_simulated` so demo and live complaints never mix.
   - Leverages Phase 2 GiST index `idx_complaints_location_point`.
2. `public.resolve_verified_jurisdiction(p_lat, p_lng, p_location_precision)`
   - Uses both `ST_Contains` and `ST_Within` on `public.jurisdiction_boundaries` (GiST-indexed `geom`).
   - Refuses `LOCALITY_APPROXIMATE` / `LOCATION_UNVERIFIED` points.
   - Never invents polygons when `jurisdiction_boundaries` is empty.
3. `public.aggregate_complaint_heatmap(p_period_start, p_period_end, p_projected_srid, p_cell_size_meters, p_min_reports, p_category, p_is_simulated)`
   - Projects points using `ST_Transform(location_point, p_projected_srid)` and snaps to a metric grid via `ST_SnapToGrid`.
   - Enforces `HAVING count(DISTINCT id) >= GREATEST(5, p_min_reports)`.
   - Locks `search_path = ''` and revokes `PUBLIC` execute.
