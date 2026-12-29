# Evaluation & Local Performance Results (Measured)

All figures below were measured directly on `2026-12-29` against actual repository code — zero fabricated numbers.

## 1. Deterministic Baseline Evaluation (`v1.0.0-demo`, 18 synthetic examples)
| Task | Language | `n` | Before Phase 12 Fix | After Phase 12 Fix |
| :--- | :--- | :---: | :--- | :--- |
| `issue_understanding` | `te` | 4 | Exact `0.75`, Macro-F1 `0.75` | Exact `1.00`, Macro-F1 `1.00` |
| `issue_understanding` | `en` | 4 | Exact `1.00`, Macro-F1 `1.00` | Exact `1.00`, Macro-F1 `1.00` |
| `issue_understanding` | `mixed` | 3 | Exact `0.6667`, Macro-F1 `0.9333` | Exact `1.00`, Macro-F1 `1.00` |
| `issue_understanding` | `all` | 11 | Exact `0.8182`, Macro-F1 `0.8909` | Exact `1.00`, Macro-F1 `1.00` |
| `department_routing` | `all` | 3 | Acc `1.00`, Macro-F1 `1.00` | Acc `1.00`, Macro-F1 `1.00` |
| `rag_retrieval` | `all` | 4 | Recall@1 `0.75`, MRR `0.75`, Abstention `0.25` | Recall@1 `0.75`, MRR `0.75`, Abstention `0.25` |
| `agent_workflow` | `all` | 2 | Approval `1.00`, Unauth `0.00` | Approval `1.00`, Unauth `0.00` |

> **Caveat:** Synthetic seed set contains 18 examples only; production evaluation requires 100–500+ human-reviewed examples per task. Live Gemini LLM, Vision, and consented Telugu/English Sarvam STT WER evaluations have **not** been executed yet.

## 2. Measured Local Compute Latencies
| Operation | Measured Latency | Notes |
| :--- | :---: | :--- |
| Baseline evaluation suite (`18` examples) | `0.97 ms` | Pure local Python |
| Projected UTM DBSCAN clustering (`demo`) | `0.62 ms` | `EPSG:32644`, `eps=350m`, `min_samples=3` |
| Image validation + EXIF/GPS stripping (`400x300` JPEG) | `3.32 ms` | Pillow 13 pixel rebuild |
| `GET /api/v1/health` (`n=20`, incl. live Supabase HTTPS check) | `p50: 767.31 ms` / `p95: 1204.44 ms` | Live HTTPS round-trip to Supabase (`404` until migrations pushed) |
