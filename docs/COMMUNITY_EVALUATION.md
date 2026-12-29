# Community Intelligence Evaluation & Limitations

## Synthetic Demonstration Dataset
`apps/api/app/community/demo_data.py` provides a reproducible dataset (`is_simulated = True`) using explicitly fictional Andhra Pradesh localities:
- **Demo Sector Alpha (Fictional):** 7 drainage/sewage/stagnant-water complaints forming a visible hotspot + environmental health signal + recurring reports across equal 7-day windows.
- **Demo Colony Beta (Fictional):** 6 garbage/sanitation complaints forming a visible hotspot.
- **Demo Village Gamma (Fictional):** 5 drinking-water complaints forming a visible rural cluster.
- **Demo Ward Delta (Fictional):** 5 streetlight complaints forming a visible urban cluster.
- **Demo Localities Epsilon & Zeta (Fictional):** 2 isolated complaints below the privacy threshold (suppressed from the heatmap).
- **Unlocated entries:** 2 complaints missing GPS (`LOCATION_UNVERIFIED`), excluded from map and clusters.

## Automated Verification Coverage
`apps/api/tests/test_community_intelligence.py` verifies:
- Coordinate bounds, NaN/Inf, `(0,0)` Null Island rejection, and precision downgrades without GPS consent.
- Unverified jurisdiction reporting when polygons are absent and exact ray-casting matches when polygons are supplied.
- Metric UTM projection accuracy and `EPSG:4326` rejection for metric clustering.
- Category-specific DBSCAN clustering, cluster key reproducibility, and privacy suppression below 5 distinct reports.
- Multi-factor duplicate vs related vs independent separation, `pgvector_cosine` vector scoring, and `auto_merged == False`.
- Equivalent-period trend comparisons without fabricated population rates.
- API RBAC (`403` for citizens on officer endpoints), zero PII/exact-coord leakage on `/heatmap`, and strict `demo` vs `live` isolation.
- Agent 4 (`run_community_intelligence`) + LangGraph orchestrator integration.

## Remaining Real-World Validation Needs
- Apply migrations `000100`–`000900` to the remote Supabase PostgreSQL database with PostGIS enabled.
- Load verified official administrative boundary polygons before enabling official boundary matching.
- Confirm embedding model and vector dimensions before adding a `vector(<dim>)` column and HNSW/IVFFlat index on `document_chunks` / complaints.
- Evaluate precision/recall on human-annotated real civic complaints once live data collection begins.
