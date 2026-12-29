# Technical Judge Q&A (Concise)

- **How do you verify an agent actually ran?** The LangGraph orchestrator appends executed node names into `state["trace"]` (`voice_context` → `issue_extraction` → `location_validation` → `jurisdiction_identification` → `duplicate_detection` → `health_risk_assessment` → `action_planning` → `government_destination_selection` → `voice_response`).
- **Why metric UTM (`EPSG:32644`) instead of lat/lng degrees?** Degree spacing shrinks with `cos(latitude)`, breaking meter-based DBSCAN `eps` thresholds.
- **How do you prevent unapproved external actions?** LangGraph `interrupt()` pauses before submission, backend consent checks return `403`, and DB `CHECK` constraints enforce `approval_required = true`.
- **What did your own testing catch today?** Rehearsing the exact Telugu sentence caught plural `"నీళ్లు నిలిచిపోయాయి"` missing `stagnant_water`; adding the synonym raised rehearsal extraction from `2/3` to `3/3` issues across all 3 runs.
- **What is NOT live yet?** Remote Supabase migration push (`000100`–`001200`), `GEMINI_API_KEY` probe fix, Sarvam TTS speaker IDs, official government API credentials, and Cloud Run/Vercel public URLs.
