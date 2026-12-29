# Community Intelligence & Geographic AI Architecture (Phase 7)

## Overview
Phase 7 upgrades **PRAJAVOICE 360** from individual complaint triage to explainable, privacy-preserving community intelligence.

## Module Layout
`apps/api/app/community/`
- `config.py` — Explicit CRS, DBSCAN, duplicate-scoring, and privacy thresholds.
- `schemas.py` — Typed Pydantic contracts for locations, clusters, heatmaps, trends, duplicates, insights, and department analytics.
- `geography/`
  - `location_validator.py` — Bounds/Null-Island validation and precision tiering (`GPS_VERIFIED`, `ADDRESS_CONFIRMED`, `LOCALITY_APPROXIMATE`, `LOCATION_UNVERIFIED`).
  - `jurisdiction_resolver.py` — Deterministic polygon containment (`ST_Contains`/`ST_Within` contract; ray-casting test engine). Never fabricates official boundaries.
  - `spatial_queries.py` — Snyder WGS84 ↔ UTM Transverse Mercator metric projection, Haversine distance, PostGIS query builders, and `find_nearby_complaints()`.
  - `geographic_clustering.py` — Exact metric DBSCAN in projected UTM coordinates, category-specific grouping, deterministic SHA-256 cluster keys.
  - `heatmap_service.py` — Fixed-grid metric aggregation with `min_distinct_reports >= 5` suppression.
- `intelligence/`
  - `duplicate_detector.py` — 5-factor scoring (geo, category, semantic/pgvector cosine or lexical fallback, time, description).
  - `issue_categorizer.py` — Canonical category normalization.
  - `trend_analyzer.py` — Equal-length period comparisons (`24h`, `7d`, `30d`).
  - `hotspot_detector.py` — Reuses Agent 5 (`public_health_risk.py`) safety invariants.
  - `impact_estimator.py` — Observed-report-only impact summaries (no fabricated populations).
  - `insight_generator.py` — Bilingual EN/TE evidence-backed insights.
- `analytics/` — KPI overview, time-series wrappers, and department recommendation analytics.
- `demo_data.py` — Reproducible synthetic Andhra Pradesh dataset (`is_simulated = True`, fictional locality names).
- `service.py` — Strict `demo` vs `live` dataset isolation and cluster human-review tracking.

## Integration Points
- **Agent 4 (`apps/api/app/agents/community_intelligence.py`)** directly invokes the Phase 7 location validator, multi-factor duplicate scorer, and metric DBSCAN clusterer inside the existing LangGraph workflow.
- **Database (`infra/supabase/migrations/20261229000900_community_intelligence.sql`)** reuses Phase 2 tables and adds `community_analysis_runs`, `complaint_clusters`, `cluster_complaint_links`, `community_insights`, and `geographic_analytics_cache`.
- **Dashboard (`/thor/community-intelligence`)** renders Leaflet interactive aggregated heatmaps, cluster explorer with officer review buttons, trend charts, evidence-backed insights, and department analytics.

## Known Limitations
- Remote Supabase migrations (`000100`–`000900`) have not been applied yet; `live` dataset endpoints honestly return empty results without mixing synthetic demo data.
- `pgvector` embedding dimensions remain deferred until an embedding model is confirmed; duplicate semantic scoring currently falls back to lexical similarity (`semantic_method: "lexical_fallback"`).
