# PRAJAVOICE 360 — Agentic AI Architecture (Phase 5)

## Overview

The **THOR Agentic AI Brain** coordinates **8 independently testable agents** inside a durable **LangGraph** `StateGraph`, backed by the official **`google-genai`** Python SDK (`gemini-2.5-flash` via `GEMINI_MODEL`, never hardcoded and never using deprecated `google-generativeai`).

| # | Agent | Module | Key Invariant |
|---|---|---|---|
| 1 | Voice Intelligence | `app/agents/voice_intelligence.py` | Preserves exact Sarvam transcript; asks bilingual follow-ups |
| 2 | Issue Understanding | `app/agents/issue_understanding.py` | Extracts multiple independent issues via Gemini or deterministic fallback |
| 3 | Jurisdiction & Department | `app/agents/jurisdiction_agent.py` | Uses PostGIS `lookup_jurisdiction_by_point` — never LLM boundary guesses |
| 4 | Community Intelligence | `app/agents/community_intelligence.py` | Finds duplicate/cluster candidates — never auto-merges |
| 5 | Public Health Risk | `app/agents/public_health_risk.py` | `is_medical_diagnosis = False`, `declares_outbreak = False`, `human_review_required = True` |
| 6 | Action Planning | `app/agents/action_planning.py` | `status = "ai_recommendation"`, `approval_required = True`, `officially_issued = False` |
| 7 | Resolution Monitoring | `app/agents/resolution_monitoring.py` | Never closes complaints without verified evidence + officer confirmation |
| 8 | Government Integration | `app/agents/government_integration.py` | Routes via GOVCONNECT 360 registry; never fabricates external IDs |
