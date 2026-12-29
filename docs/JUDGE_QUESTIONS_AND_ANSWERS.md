# Judge Questions & Honest Answers

**Q: Are complaints really submitted to government portals?**  
A: No. Without official government API credentials, GOVCONNECT 360 runs in `mock` mode generating clearly labeled `DEMO-PUR-...` / `DEMO-MEE-...` / `DEMO-CPG-...` / `DEMO-HLT-...` reference IDs. Our provider-neutral interface lets authorized APIs drop in later without rewriting the app.

**Q: Can an AI agent diagnose a disease or declare an outbreak?**  
A: Never. Database CHECK constraints and Pydantic `Literal[False]` invariants guarantee `is_confirmed_diagnosis = false` and `declares_outbreak = false`. Every sanitation alert requires human officer review.

**Q: How do you protect citizen location privacy?**  
A: General heatmaps snap points in projected metric UTM coordinates (`EPSG:32644`) and suppress every cell with fewer than `5` distinct reports. Uploaded optional photos have all EXIF/GPS metadata stripped server-side.

**Q: Did you fine-tune Gemini?**  
A: No paid training job has been run. THOR Model Lab exports/validates exact Vertex AI SFT JSONL format and blocks paid submissions behind `ENABLE_FINE_TUNING=false` and `ALLOW_PAID_TUNING_JOBS=false`.

**Q: How does this help illiterate or rural citizens?**  
A: Voice is primary (Telugu, English, code-mixed), follow-ups are conversational, no citizen PDF uploads or complex forms are required, and consent is confirmed verbally.
