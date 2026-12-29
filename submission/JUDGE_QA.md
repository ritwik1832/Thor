# Judge Questions & Honest Technical Answers (25 Q&A)

1. **Why is this different from a chatbot?** It decomposes multi-issue complaints, runs spatial DBSCAN clustering, screens health signals, validates optional photos, enforces human approval interrupts, tracks 8 lifecycle SLA signals, and routes to structured department/portal connectors.
2. **Why do we need nine agents?** Strict separation of concerns (voice, extraction, GIS jurisdiction, community clustering, health screening, action planning, monitoring, gov integration, vision) keeps every agent independently testable and auditable.
3. **How does LangGraph coordinate them?** Via typed `ThorWorkflowState`, conditional edges (health agent runs only when signals match), and durable `interrupt()` / `Command(resume=...)` human-consent gates.
4. **Why Sarvam AI?** Purpose-built Indian-language speech models (`saaras:v4` codemix STT and `bulbul:v4-flash` TTS) supporting Telugu, English, and Telugu-English mixed speech.
5. **How do you handle Telugu-English mixed speech?** `saaras:v4` runs in `codemix` mode, paired with bilingual rule/schema extraction and multilingual verbal intent detection.
6. **How does location identification work?** Explicit GPS permission first; otherwise spoken village/locality confirmation. Coordinates carry explicit precision tiers (`GPS_VERIFIED`, `ADDRESS_CONFIRMED`, `LOCALITY_APPROXIMATE`, `LOCATION_UNVERIFIED`).
7. **How does jurisdiction mapping work?** Deterministic PostGIS `ST_Contains` / `ST_Within` queries over verified polygons — LLMs are never permitted to guess administrative boundaries.
8. **How does duplicate detection work?** 5-factor scoring (geo proximity, category affinity, semantic cosine or lexical fallback, time proximity, description Jaccard). Originals are never auto-merged or deleted.
9. **How does the RAG engine prevent hallucinations?** Citizens never upload PDFs; an internal knowledge base answers strictly verified service topics and abstains (`dept=None, cat=None`) on out-of-scope queries.
10. **How does image analysis work?** Optional JPEG/PNG/WebP uploads pass magic-byte + Pillow verification, orientation normalization, resizing, and full EXIF/GPS stripping before `google-genai` multimodal inference.
11. **Why aren't vision confidence scores probabilities?** Raw model scores are explicitly labeled `estimated_model_score` (uncalibrated) alongside limitations such as daylight streetlight visibility.
12. **How do you protect citizen information?** Supabase RLS on every table (zero `USING (true)`), private `complaint-evidence` bucket, `>= 5` distinct report heatmap suppression, EXIF/GPS stripping, and PII redaction in Model Lab.
13. **How does GOVCONNECT work without official API credentials?** Through a provider-neutral adapter running in clearly labeled `mock` mode (`DEMO-PUR`, `DEMO-MEE`, `DEMO-CPG`, `DEMO-HLT`) plus Assisted Portal handoff design.
14. **What happens when a government portal is unavailable?** Submissions fail honestly without generating fabricated reference IDs; assisted portal mode prepares a package for citizen handoff.
15. **How do you prevent duplicate submissions?** Deterministic idempotency keys (`complaint_id` + `provider_code` + `citizen_id`) verified in tests.
16. **How do we verify complaint resolution?** Lifecycle FSM blocks `resolved` / `closed` unless both explicit `officer_confirmed = true` and before/after evidence exist.
17. **What happens when the citizen rejects a resolution?** Valid FSM transitions reopen the case (`resolved` → `reopened`), incrementing `reopen_count` and triggering escalation recommendation at `>= 2`.
18. **Can an AI agent diagnose a disease or declare an outbreak?** Never. Both Pydantic `Literal[False]` and PostgreSQL `CHECK` constraints enforce `is_confirmed_diagnosis = false` and `declares_outbreak = false`.
19. **How do you measure AI accuracy?** Via THOR Model Lab (`classification`, `extraction`, `speech` WER, `retrieval` Recall@K/MRR, `vision`, `workflow`) evaluated on leakage-free stratified group splits.
20. **Which models were actually fine-tuned?** **None yet.** Paid Vertex AI SFT is locked behind `ENABLE_FINE_TUNING=false` and `ALLOW_PAID_TUNING_JOBS=false`; only JSONL export/validation and dry-runs were executed.
21. **Why not fine-tune jurisdiction or government rules?** Boundaries belong in PostGIS; changing rules belong in RAG; approvals belong in deterministic code.
22. **What happens if Gemini or Sarvam goes down?** Gemini falls back transparently to deterministic extraction (`analysis_source: "deterministic_rules"`); Sarvam unavailability enables typed command alternatives without faking speech.
23. **Can a citizen access another citizen's complaints or admin tools?** No. Verified profile-role RBAC returns HTTP `403` and PostgreSQL RLS isolates citizen rows.
24. **What are the current limitations?** Unpushed remote Supabase migrations, `GEMINI_API_KEY` probe error, unset Sarvam TTS speaker IDs, mock-only GOVCONNECT, unmeasured live human speech WER.
25. **How can the system scale?** Stateless FastAPI on Cloud Run, static/edge Next.js on Vercel, GiST-indexed PostGIS spatial queries, provider-neutral connectors, and metric grid caching.
