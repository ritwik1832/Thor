# Evaluation Results & Real Evidence

## Automated Test Suites (Verified 2026-12-29)
- **Backend (`apps/api`):** `ruff check .` passed · **`70 passed, 0 failed, 0 skipped`** (`pytest -v`, 4.18s)
- **Frontend (`apps/web`):** `eslint` passed · `tsc --noEmit` passed · **`10 test files / 21 tests passed`** (`vitest run`) · `next build` succeeded (**13 routes**)

## Deterministic Baseline Evaluation (`THOR Model Lab`, `v1.0.0-demo`, `n=18` synthetic)
| Task | Language | `n` | Before Phase 12 Fix | After Phase 12 Fix |
| :--- | :--- | :---: | :--- | :--- |
| `issue_understanding` | `te` | 4 | Exact `0.75`, Macro-F1 `0.75` | Exact `1.00`, Macro-F1 `1.00` |
| `issue_understanding` | `en` | 4 | Exact `1.00`, Macro-F1 `1.00` | Exact `1.00`, Macro-F1 `1.00` |
| `issue_understanding` | `mixed` | 3 | Exact `0.6667`, Macro-F1 `0.9333` | Exact `1.00`, Macro-F1 `1.00` |
| `issue_understanding` | `all` | 11 | Exact `0.8182`, Macro-F1 `0.8909` | Exact `1.00`, Macro-F1 `1.00` |
| `department_routing` | `all` | 3 | Acc `1.00`, Macro-F1 `1.00` | Acc `1.00`, Macro-F1 `1.00` |
| `rag_retrieval` | `all` | 4 | Recall@1 `0.75`, MRR `0.75`, Abstention `0.25` | Recall@1 `0.75`, MRR `0.75`, Abstention `0.25` |
| `agent_workflow` | `all` | 2 | Approval `1.00`, Unauth `0.00` | Approval `1.00`, Unauth `0.00` |

## Real Measured Local Latencies
| Operation | Value |
| :--- | :---: |
| Baseline evaluation (`18` examples) | `0.97 ms` |
| Metric UTM DBSCAN (`demo`) | `0.62 ms` |
| Vision JPEG validation + EXIF/GPS strip (`400x300`) | `3.32 ms` |
| `GET /api/v1/health` (`n=20`, incl. live Supabase HTTPS check) | `p50: 767.31 ms` / `p95: 1204.44 ms` |

## Not Yet Measured (Honest Gaps)
- Live Telugu / English / code-mixed human speech **WER**: **NOT MEASURED**
- Live TTS first-audio latency (`bulbul:v4-flash`): **NOT MEASURED**
- Live Gemini LLM & Vision accuracy on real photos: **NOT MEASURED**
- Actual rural citizen usability study (`n >= 5` participants): **NOT MEASURED** (protocol prepared in `docs/USABILITY_TESTING_PROTOCOL.md`)
- Remote fine-tuned model vs baseline comparison: **NOT MEASURED** (no paid training job run)
