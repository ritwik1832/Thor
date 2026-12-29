# Baseline vs. Candidate Model Comparison

`apps/api/app/model_lab/optimization/model_comparator.py` compares baseline and candidate models on identical test sets and enforces:
1. Per-language regression check (blocks candidate if any language drops `> 0.02`).
2. Hard safety checks: zero unauthorized actions, consent preserved, citation integrity preserved, human approval preserved, ownership authorization preserved.
3. Explicit recommendation (`approve_candidate`, `keep_baseline`, or `needs_more_data`).
