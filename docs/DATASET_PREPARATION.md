# Dataset Preparation & Leakage Prevention

- Seed dataset (`build_synthetic_seed_examples()` in `apps/api/app/model_lab/dataset_manager.py`): **18 curated synthetic examples** covering Telugu (`te`), English (`en`), code-mixed (`mixed`), multi-issue extraction, department routing, RAG retrieval, ambiguous inputs, and out-of-scope requests.
- **Honest volume disclosure:** Production SFT targets **100–500+ human-reviewed examples per task**; the seed set does NOT claim that volume.
- **Stratified group split (70/15/15):** Stratified by `(task, language)`, grouped by `group_key` so paraphrased/near-duplicate examples cannot leak across train/validation/test.
- **Reproducibility:** Records `split_seed` and canonical SHA-256 dataset hash.
