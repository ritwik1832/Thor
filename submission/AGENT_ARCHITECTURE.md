# Nine-Agent THOR Architecture

1. **Voice Intelligence Agent** (`agents/voice_intelligence.py`) — Preserves Telugu/English/code-mixed transcripts, detects missing location context, asks follow-ups.
2. **Issue Understanding Agent** (`agents/issue_understanding.py`) — Multi-issue decomposition into typed categories; Gemini structured output with deterministic fallback.
3. **Jurisdiction & Department Agent** (`agents/jurisdiction_agent.py`) — Deterministic PostGIS boundary contract (`ST_Contains`/`ST_Within`) — never LLM boundary guessing.
4. **Community Intelligence Agent** (`agents/community_intelligence.py` + `app/community/`) — Projected UTM DBSCAN (`EPSG:32644`), 5-factor duplicate detection (never auto-merges).
5. **Public Health Risk Intelligence Agent** (`agents/public_health_risk.py`) — Sanitation/environmental screening only; never diagnoses diseases or declares outbreaks.
6. **Action Planning Agent** (`agents/action_planning.py`) — Draft recommendations marked `officially_issued = False`, `approval_required = True`.
7. **Resolution Monitoring Agent** (`agents/resolution_monitoring.py` + `app/monitoring/`) — 8 SLA/stall/reopen/evidence signals + immutable lifecycle audit FSM.
8. **Government Integration Agent** (`agents/government_integration.py` + `app/govconnect/`) — Explicit consent gate + provider-neutral mock/assisted connectors (`DEMO-...`).
9. **Vision Intelligence Agent** (`app/vision/`) — Optional EXIF/GPS-stripped JPEG/PNG/WebP analysis with uncalibrated `estimated_model_score` and daylight streetlight caveats.
