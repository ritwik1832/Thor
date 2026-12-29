# Project Abstract — PRAJAVOICE 360

**Team:** Thor  
**Category:** Agentic AI — Voice Agent  
**Tagline:** *One voice interaction should be enough to access a government service.*

PRAJAVOICE 360 (ప్రజావాయిస్ 360) is a multilingual (Telugu & English), voice-first, multi-agent governance and community health intelligence platform designed for both urban and rural citizens — especially those with limited digital literacy.

Rather than forcing citizens to read government documents, upload PDFs, navigate department lists, or complete complex forms, a citizen simply speaks a problem in Telugu, English, or code-mixed speech. The **Sarvam AI** real-time voice engine (`saaras:v4` STT / `bulbul:v4-flash` TTS) feeds transcripts into a **9-agent THOR architecture** orchestrated with **LangGraph** and **Google Gemini** (`google-genai`).

Specialized agents extract multiple independent issues from a single sentence, ask verbally for missing location details, map verified geographic boundaries via **PostGIS**, identify related/duplicate complaints without auto-merging, screen non-diagnostic environmental sanitation signals, retrieve plain-language public service information from an internal knowledge base, prepare action recommendations, and request explicit verbal consent before submitting through **GOVCONNECT 360**. In the current hackathon environment without official government API credentials, GOVCONNECT runs in strictly labeled **mock mode** (`DEMO-PUR`, `DEMO-MEE`, `DEMO-CPG`, `DEMO-HLT`).

Post-submission, **Community Intelligence** aggregates complaints in projected metric UTM coordinates (`EPSG:32644`) using DBSCAN while suppressing cells with fewer than 5 distinct reports for privacy. **Optional Vision Intelligence** validates and strips EXIF/GPS metadata from citizen photos before multimodal assessment. **Resolution Monitoring** enforces an audited finite-state lifecycle requiring human officer approval and evidence before closure. **THOR Model Lab** provides reproducible baseline evaluation, PII-redacted datasets, and locked Vertex AI fine-tuning safety gates.

**Tech Stack:** Next.js 16, React 19, TypeScript, Tailwind CSS, Leaflet, FastAPI, Python 3.13, LangGraph, Google Gemini (`google-genai`), Sarvam AI, Pillow, Supabase PostgreSQL / PostGIS / pgvector / Auth / Storage, Vercel, Google Cloud Run.
