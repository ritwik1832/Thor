# Live Demonstration Runbook

1. **Pre-stage (2 min before pitch):** Open `/admin/demo-control`, click **Reset Demo Dataset**, confirm `GOVCONNECT: mock` badge.
2. **Citizen View (`/citizen/home`):** Switch language to **తెలుగు**. Speak (or enter via typed fallback if mic/network is noisy):
   `"మా గ్రామంలో డ్రైనేజ్ బ్లాక్ అయింది. మూడు రోజులుగా చెత్త కూడా తీసుకెళ్లలేదు. స్కూల్ దగ్గర నీళ్లు నిలిచిపోయాయి."`
3. **Location & Optional Photo:** Respond `"రామపురం గ్రామం"`. Show optional photo control (skip or upload sample JPEG — EXIF/GPS stripped).
4. **Verbal Consent & Mock Submission:** Say **"అవును"**. Show `DEMO-MEE-...` reference labeled **SIMULATED DEMO — NOT SUBMITTED TO GOVERNMENT**.
5. **Officer & Geo-AI View (`/thor/community-intelligence`, `/thor/command-center`):** Show `>= 5` report privacy-suppressed Leaflet heatmap, cluster explorer, 9-agent trace, and Phase 9 escalation recommendation.
6. **Status Retrieval (`/citizen/home`):** Ask `"నా ఫిర్యాదు <DEMO-REF> స్థితి ఏమిటి?"`.
7. **Model Lab (`/thor/model-lab`):** Show real measured baseline evaluation and locked paid fine-tuning safety gates.
