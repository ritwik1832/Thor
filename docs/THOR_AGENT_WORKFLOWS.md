# PRAJAVOICE 360 — THOR LangGraph Workflows

```text
START
  → voice_context
  → issue_extraction
  → location_validation
  → jurisdiction_identification
  → duplicate_detection
  → [conditional: health_risk_assessment if health/sanitation signal]
  → action_planning
  → government_destination_selection
  → [conditional: citizen_review_and_consent (LangGraph interrupt())]
  → authorization_check
  → [conditional: govconnect_submission (sandbox / authorized connector)]
  → external_status_monitoring
  → voice_response
  → END
```

- Uses `langgraph.checkpoint.memory.MemorySaver` in tests and supports `langgraph-checkpoint-sqlite` (`SqliteSaver`) for durable checkpointing across restarts.
- Pauses cleanly via `interrupt()` before any external portal submission and resumes strictly with `Command(resume={"consent_given": bool})`.
- Minimizes state to exclude unnecessary citizen PII.
