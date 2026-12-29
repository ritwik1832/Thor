# PRAJAVOICE 360 — 5-Minute Hackathon Demonstration Script

## Pre-Demo Checklist
1. Sign in as Officer/Admin on `/admin/demo-control` and click **Reset Demo Dataset**.
2. Confirm `GOVCONNECT_MODE=mock` badge is visible.
3. Keep backup text command input ready if microphone/network fails (clearly label any fallback).

## Timeline
- **Minute 1 — Telugu Voice First (`/citizen/home`):** Citizen selects Telugu and speaks: *"మా గ్రామంలో డ్రైనేజ్ బ్లాక్ అయింది, మూడు రోజులుగా చెత్త తీసుకెళ్లలేదు, పాఠశాల దగ్గర వీధి దీపాలు వెలగడం లేదు."* (Zero typing, zero PDF uploads.)
- **Minute 2 — Multi-Issue Extraction & 9-Agent Coordination:** Show THOR extracting `drainage`, `garbage`, and `streetlight` independently, asking for missing location via voice, confirming rural locality (`రామపురం గ్రామం`), checking community clusters, and screening sanitation health signals without diagnosing diseases.
- **Minute 3 — Optional Photo & GOVCONNECT Mock Submission:** Show optional `OptionalPhotoCapture` (EXIF/GPS stripped server-side, skippable!), then verbal `"అవును"` consent triggering automatic mock `DEMO-MEE-...` reference generation. Clearly state: *SIMULATED DEMO — NOT SUBMITTED TO GOVERNMENT.*
- **Minute 4 — Officer Dashboard, Community AI & Escalation (`/thor/community-intelligence`, `/thor/command-center`):** Show privacy-aggregated Leaflet heatmap (`>= 5` distinct reports), cluster explorer, officer review, Phase 9 SLA delay & tiered escalation recommendation (`auto_dispatched = false`), and before/after vision comparison guard.
- **Minute 5 — Voice Status Retrieval & Model Lab (`/citizen/home`, `/thor/model-lab`):** Citizen asks *"నా ఫిర్యాదు స్థితి ఏమిటి?"*, hears the persisted simulated status, and judges see honest baseline metrics + locked paid fine-tuning safety gate.

## Backup Plan
- **Sarvam unavailable:** Use the typed voice command input on `/citizen/home` (clearly explain live STT is bypassed).
- **Gemini unavailable:** Deterministic extraction & rule-based fallbacks keep the core workflow functional (`analysis_source: "deterministic_rules"`).
- **Remote Supabase unavailable:** Demo flows run against clearly marked synthetic demo datasets (`is_simulated=true`).
