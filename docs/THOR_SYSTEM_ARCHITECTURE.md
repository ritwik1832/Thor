# THOR System Architecture

```mermaid
flowchart TD
    Citizen["Citizen (Voice / Telugu & English)"] --> Web["Next.js 16 (Vercel) + Thor UI"]
    Web -->|WSS Audio / REST| API["FastAPI (Cloud Run)"]
    API --> Voice["Sarvam STT (saaras:v4) / TTS (bulbul:v4-flash)"]
    API --> Graph["LangGraph 8-Agent Orchestrator"]
    API --> Vision["Phase 8 Vision Agent (EXIF/GPS stripped)"]
    Graph --> KB["Internal Knowledge Base (No citizen PDFs)"]
    Graph --> Community["Phase 7 UTM DBSCAN + PostGIS"]
    Graph --> Monitor["Phase 9 FSM + Escalation Recommendations"]
    Graph -->|Explicit Verbal Consent| Gov["GOVCONNECT 360 (Mock / Assisted)"]
    API --> DB["Supabase PostgreSQL + PostGIS + RLS + Storage"]
    API --> Lab["Phase 10 THOR Model Lab (Locked Paid Tuning)"]
```
