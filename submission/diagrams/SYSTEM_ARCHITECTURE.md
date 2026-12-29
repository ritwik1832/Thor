# Final System Architecture Diagram

```mermaid
flowchart TD
    Citizen["Citizen Voice Interface (Next.js 16 / Telugu & English)"]
    Voice["Sarvam Voice Engine (saaras:v4 STT / bulbul:v4-flash TTS)"]
    Orch["THOR Central Orchestrator (FastAPI + LangGraph)"]
    Agents["9 Specialized Agents (Agents 1-8 + Vision Agent 9)"]
    DB["Supabase (PostgreSQL + PostGIS + pgvector* + Auth + Storage)"]
    Gov["GOVCONNECT 360 (Mock / Assisted Gateway)"]
    Mon["Resolution Monitoring (FSM + Escalation + Audit)"]
    Resp["Citizen Voice Response (Telugu / English TTS)"]

    Citizen --> Voice
    Voice --> Orch
    Orch --> Agents
    Agents <--> DB
    Agents -->|Explicit Verbal Consent| Gov
    Gov --> Mon
    Mon --> DB
    Mon --> Resp
    Resp --> Citizen
```

*`pgvector` extension enabled in schema; embedding vector dimension intentionally deferred until model confirmation.*
