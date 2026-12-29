# Community Intelligence Privacy & Security Safeguards

## Non-Negotiable Data Minimization
General community dashboards, cluster lists, and heatmaps **never** expose:
- Citizen names or phone numbers
- Personal street addresses
- Exact private GPS coordinates
- Raw voice transcripts or audio recordings

## Aggregation & Suppression Threshold
- Minimum threshold: **5 distinct reports** (`privacy_min_reports = 5`, floor enforced at both API `ge=5` and PostgreSQL `GREATEST(5, p_min_reports)`).
- Grid cells and clusters below the threshold are suppressed (`suppressed_cell_count` / `suppressed_clusters`).
- Returned aggregated centroids are rounded to `4` decimal places (~11m precision) over fixed metric grid cells to resist differencing attacks.

## Authorization & RLS
- Every `/api/v1/community/*` endpoint requires verified Supabase Auth (`get_current_user`).
- Officer/admin RBAC (`_require_staff`) restricts overview, clusters, member drilldown, duplicates, insights, trends, department analytics, analysis runs, and cluster reviews.
- RLS is enabled on all 5 new Phase 7 tables with zero unrestricted `USING (true)` or `WITH CHECK (true)` policies.
- Citizens cannot query other citizens' complaints or unaggregated cluster links.

## Demo vs. Live Isolation
- Simulated records carry `is_simulated = true` and render a prominent `DEMO DATA` banner.
- Functions raise `ValueError` if simulated and live records are passed together into clustering or duplicate detection.
