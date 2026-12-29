# Gemini Supervised Fine-Tuning (Vertex AI)

- **Important:** Ordinary Gemini Developer API keys do **not** provide Vertex AI supervised fine-tuning. Tuning requires a GCP project, enabled Vertex AI API, billing, IAM permissions, Cloud Storage (`gs://`) bucket, and supported region.
- **Exact JSONL format (`gemini_tuning.py`):**
  ```json
  {"systemInstruction":{"parts":[{"text":"..."}]},"contents":[{"role":"user","parts":[{"text":"..."}]},{"role":"model","parts":[{"text":"..."}]}]}
  ```
- **Allowed SFT tasks:** structured complaint extraction, department text classification, output formatting.
- **Disallowed SFT tasks:** geographic jurisdiction boundaries (PostGIS), changing government rules (RAG), human approvals, consent enforcement.
- **Safety gate:** All 9 env vars checked by `inspect_tuning_capabilities()`; paid jobs stay locked by default.
