# Multi-Factor Duplicate & Related-Incident Detection

## Scoring Model
`apps/api/app/community/intelligence/duplicate_detector.py` evaluates pairs within the same simulation flag (`is_simulated`) using five configurable weights (summing to `1.0`):

| Factor | Default Weight | Method |
| --- | --- | --- |
| Geographic proximity | `0.30` | Linear decay within `search_radius_meters` (default `500m`) |
| Category similarity | `0.20` | Exact Jaccard + `0.55` civic-affinity pair bonus (e.g. `drainage` ↔ `sewage`) |
| Semantic similarity | `0.20` | `pgvector_cosine` when embeddings exist; `lexical_fallback` otherwise |
| Temporal proximity | `0.15` | Linear decay within `duplicate_time_window_hours` (default `168h` / 7d) |
| Description similarity | `0.15` | Token Jaccard supporting English + Telugu Unicode (`\u0C00-\u0C7F`) |

## Relationship Separation
- `duplicate_report`: `score >= 0.62` **and** exact category overlap.
- `related_incident`: `score >= 0.38` **and** category similarity > 0 (e.g., drainage blockage and nearby sewage overflow).
- `independent_same_locality`: Below thresholds or unrelated categories.

## Governance Safety
- **Never auto-merges or deletes** any citizen complaint (`auto_merged = False`).
- All records in `public.duplicate_links` default to `review_status = 'candidate'` for human officer review.
- `semantic_method` honestly reports `lexical_fallback` when embeddings are absent.
