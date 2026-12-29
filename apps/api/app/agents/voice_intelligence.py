"""Agent 1: Voice Intelligence Agent — preserves transcript & finds missing context."""

from __future__ import annotations

import re

from app.agents.schemas import VoiceContextInput, VoiceContextOutput

_DURATION_RE = re.compile(
    r"(\b\d+\s*(day|days|week|weeks|month|months|hour|hours)\b|రోజులుగా|వారాలుగా|నెలలుగా)",
    re.IGNORECASE,
)
_TELUGU_RE = re.compile(r"[\u0C00-\u0C7F]")


def run_voice_intelligence(payload: VoiceContextInput) -> VoiceContextOutput:
    """Preserve exact Sarvam transcript, detect language script, and ask follow-up questions."""
    transcript = payload.transcript.strip()
    detected = payload.detected_language
    if detected == "auto":
        has_te = bool(_TELUGU_RE.search(transcript))
        has_en = bool(re.search(r"[a-zA-Z]{2,}", transcript))
        detected = "mixed" if (has_te and has_en) else ("te-IN" if has_te else "en-IN")

    missing: list[str] = []
    follow_en: list[str] = []
    follow_te: list[str] = []

    if (payload.latitude is None or payload.longitude is None) and not (
        payload.location_hint or ""
    ).strip():
        missing.append("location")
        follow_en.append("Please share your exact street, ward, village name, or GPS location.")
        follow_te.append(
            "దయచేసి మీ వీధి, వార్డు, గ్రామం పేరు లేదా GPS లొకేషన్ తెలియజేయండి."
        )

    if not _DURATION_RE.search(transcript):
        missing.append("duration")
        follow_en.append("How long has this problem been occurring?")
        follow_te.append("ఈ సమస్య ఎన్ని రోజులుగా ఉంది?")

    if payload.area_hint == "unknown":
        missing.append("area_classification")
        follow_en.append("Is this location in an urban ward or a rural village/panchayat?")
        follow_te.append("ఈ ప్రాంతం పట్టణ వార్డులో ఉందా లేక గ్రామీణ పంచాయతీలో ఉందా?")

    return VoiceContextOutput(
        original_transcript=transcript,
        detected_language=detected,
        missing_fields=missing,
        follow_up_questions_en=follow_en,
        follow_up_questions_te=follow_te,
        ready_for_extraction=bool(transcript),
    )
