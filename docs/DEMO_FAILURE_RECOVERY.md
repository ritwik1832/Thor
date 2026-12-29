# Demo Failure Recovery Playbook

| Failure | Immediate Fallback | Honest Disclosure |
| :--- | :--- | :--- |
| **Sarvam STT outage** | Use typed command box on `/citizen/home` | Tell judges live STT is bypassed for text fallback |
| **Sarvam TTS outage** | Display confirmation & status text visibly in large Telugu font | State TTS speakers/API are not active |
| **Gemini API outage** | Automatic fallback to deterministic rules (`analysis_source: "deterministic_rules"`) | Explain deterministic mode is active |
| **Supabase DB outage** | Health endpoint reports `unreachable`; demo uses isolated `is_simulated=true` dataset | Never claim remote DB persistence succeeded |
| **WebSocket disconnect** | Client stops cleanly and allows retry / manual input | Show honest `Connection error` state |
| **Slow / unavailable Vision** | Click **No, continue voice-only** | Photos are strictly optional |
| **Offline map tiles** | Aggregated overlay circles & cluster list remain visible | Show offline base-tile fallback notice |
| **Live deployment unreachable** | Run locally (`uvicorn` + `next dev`) | Disclose local rehearsal environment honestly |
