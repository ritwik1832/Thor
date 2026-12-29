# Geographic Clustering (Projected Metric DBSCAN)

## Algorithm
`cluster_complaints_dbscan()` in `apps/api/app/community/geography/geographic_clustering.py` executes exact 2D DBSCAN **after** projecting WGS84 coordinates to a metric UTM zone (default `EPSG:32644` for central/eastern Andhra Pradesh).

## Key Parameters
- `eps_meters`: `350.0` (configurable)
- `min_samples`: `3` (configurable; `>= 2`)
- `category_filter`: Clustering is always **category-specific** so unrelated nearby complaints (e.g., a pothole near a streetlight) do not merge into one artificial cluster.
- `privacy_min_reports`: `5` (clusters below 5 distinct reports are flagged `is_suppressed_for_privacy = True` and have centroids hidden on general views).

## Reproducibility
Every cluster receives a deterministic SHA-256 key encoding:
`algorithm_version | projected_crs | eps_meters | min_samples | category | sim/live | sorted member_ids`

Changing parameters automatically yields a new cluster key rather than silently mutating historical interpretations.

## Limitations
- Approximate/spoken locations (`LOCATION_UNVERIFIED`) are excluded from clustering.
- Very sparse rural areas may produce few or zero clusters under default `eps_meters = 350m`; officers can trigger parameterized runs via `POST /api/v1/community/analyze`.
- Proximity does not guarantee identical root cause; field inspection is required.
