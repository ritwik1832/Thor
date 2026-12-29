# AI Evaluation Metrics

Implemented under `apps/api/app/model_lab/metrics/`:
- **Classification (`classification.py`):** accuracy, macro precision, macro recall, macro-F1.
- **Multi-issue extraction (`extraction.py`):** exact match, precision, recall, macro-F1.
- **Speech (`speech.py`):** Levenshtein token-level Word Error Rate (WER) — requires consented real audio + verified transcripts.
- **RAG (`retrieval.py`):** Recall@K, MRR, citation precision, abstention rate.
- **Vision (`vision.py`):** classification metrics + human review enforcement + medical diagnosis rate (must stay `0.0`).
- **Workflow (`workflow.py`):** task completion, human approval enforcement, unauthorized action success rate (must stay `0.0`).
