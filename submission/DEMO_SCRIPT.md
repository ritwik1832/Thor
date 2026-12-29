# Five-Minute Live Demonstration Script

## Exact Telugu Citizen Input
> **"మా గ్రామంలో డ్రైనేజ్ బ్లాక్ అయింది. మూడు రోజులుగా చెత్త కూడా తీసుకెళ్లలేదు. స్కూల్ దగ్గర నీళ్లు నిలిచిపోయాయి."**

*(Translation: "Drainage is blocked in our village. Garbage has not been collected for three days. Water has stagnated near the school.")*

## Step-by-Step Sequence (5 Minutes)
1. **Minute 1 — `/citizen/home`:** Select **తెలుగు**. Click the large microphone button (or typed fallback if mic/network unavailable) and provide the exact sentence above. Zero forms, zero PDFs.
2. **Minute 2 — Multi-Issue & Location:** Show THOR extracting **3 independent issues** (`drainage`, `garbage`, `stagnant_water`), flagging environmental sanitation risk (non-diagnostic), checking related complaints, asking verbally for location, and accepting `"రామపురం గ్రామం"`.
3. **Minute 3 — Optional Photo & GOVCONNECT Mock Submission:** Show optional `OptionalPhotoCapture` (EXIF/GPS stripped server-side, skippable). Say **"అవును"** (`YES`) to authorize. THOR automatically submits via `mock_meekosam` and returns a unique `DEMO-MEE-...` reference ID clearly labeled **SIMULATED DEMO — NOT SUBMITTED TO GOVERNMENT**.
4. **Minute 4 — `/thor/community-intelligence`, `/thor/command-center`, `/admin/demo-control`:** Show privacy-aggregated Leaflet heatmap (`>= 5` distinct reports), officer escalation recommendation (`auto_dispatched = false`), before/after vision comparison guard, and admin service-readiness/reset console.
5. **Minute 5 — Voice Status & `/thor/model-lab`:** Citizen asks **"నా ఫిర్యాదు స్థితి ఏమిటి?"** and hears the persisted simulated status. Close on THOR Model Lab showing honest baseline metrics and locked paid fine-tuning gates.

*(If live STT/TTS is unavailable during stage demo, clearly state that the typed command fallback is active — never present a fallback as live recognition.)*
