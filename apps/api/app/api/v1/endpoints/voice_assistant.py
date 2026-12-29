"""Conversational voice-first orchestrator endpoint (ONE voice interaction -> service).

Connects existing:
- Phase 4 Sarvam voice confirmations
- Phase 5 8-agent THOR LangGraph workflow
- Internal knowledge base (hidden from citizen; zero PDF uploads)
- GOVCONNECT 360 mock government providers (automatic submission after verbal YES)
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from app.agents.issue_understanding import run_issue_understanding
from app.agents.jurisdiction_agent import run_jurisdiction_lookup
from app.agents.orchestrator import build_thor_graph
from app.core.config import Settings, get_settings
from app.core.security import AuthenticatedUser, get_current_user
from app.govconnect.schemas import ComplaintPackage
from app.govconnect.service import GovConnectService, get_govconnect_service
from app.govconnect.tracking.mock_status_engine import DEMO_RESPONSE_DISCLAIMER
from app.knowledge.internal_kb import answer_internal_service_question
from app.services.llm_service import GeminiLlmService
from app.voice.conversation_intent import detect_citizen_intent, extract_demo_reference

router = APIRouter(prefix="/voice", tags=["voice"])

# In-memory conversational session state scoped by citizen user_id (zero raw audio stored)
_CONVERSATIONS: dict[str, dict[str, Any]] = {}


class VoiceConverseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    transcript: str = Field(min_length=1, max_length=8000)
    language_code: Literal["auto", "te-IN", "en-IN"] = "auto"
    session_id: str | None = Field(default=None, max_length=120)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    location_hint: str | None = Field(default=None, max_length=240)
    area_hint: Literal["urban", "rural", "unknown"] = "unknown"


class VoiceConverseResponse(BaseModel):
    session_id: str
    state: Literal[
        "needs_location",
        "awaiting_consent",
        "submitted_demo",
        "cancelled",
        "status_reported",
        "knowledge_answered",
    ]
    spoken_text: str
    spoken_language: Literal["te-IN", "en-IN"]
    requires_consent: bool = False
    is_simulated: bool = True
    disclaimer: str = DEMO_RESPONSE_DISCLAIMER
    extracted_issues: list[dict[str, Any]] = Field(default_factory=list)
    responsible_department: str | None = None
    provider_code: str | None = None
    submission_id: str | None = None
    reference_id: str | None = None
    external_status: str | None = None
    follow_up_questions: list[str] = Field(default_factory=list)
    persisted_to_supabase: bool = False


def _detect_reply_lang(transcript: str, requested: str) -> Literal["te-IN", "en-IN"]:
    if requested == "te-IN":
        return "te-IN"
    if requested == "en-IN":
        return "en-IN"
    return "te-IN" if any("\u0c00" <= ch <= "\u0c7f" for ch in transcript) else "en-IN"


def _select_mock_provider(area_type: str, dept_codes: set[int]) -> str:
    if 25 in dept_codes and dept_codes == {25}:
        return "mock_health"
    if area_type == "rural" or 12 in dept_codes:
        return "mock_meekosam"
    if 10 in dept_codes:
        return "mock_puramithra"
    return "mock_meekosam"


def _infer_area_from_text(text: str, current: str) -> Literal["urban", "rural", "unknown"]:
    low = text.lower()
    if any(w in low for w in ("village", "panchayat", "gram", "గ్రామం", "ఊరు", "పంచాయతీ")):
        return "rural"
    if any(w in low for w in ("ward", "city", "town", "municipal", "వార్డు", "నగరం", "పట్టణం")):
        return "urban"
    return current if current in ("urban", "rural") else "unknown"  # type: ignore[return-value]


class VoiceAnalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    transcript: str = Field(min_length=1, max_length=8000)
    language_code: Literal["auto", "te-IN", "en-IN"] = "auto"
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    location_hint: str | None = Field(default=None, max_length=240)
    area_hint: Literal["urban", "rural", "unknown"] = "unknown"


class VoiceAnalyzeResponse(BaseModel):
    title: str
    description_en: str | None = None
    description_te: str | None = None
    original_transcript: str
    original_language: Literal["en", "te", "mixed"]
    categories: list[str]
    issues: list[dict[str, Any]]
    detected_location: str | None = None
    area_classification: Literal["urban", "rural", "unknown"]
    severity: Literal["low", "medium", "high", "critical"]
    department_code: int
    department_name: str
    division_note: str
    mapping_status: str = "provisional"
    analysis_source: str
    needs_citizen_confirmation: bool = True


_DIVISION_BY_CATEGORY: dict[str, str] = {
    "drainage": "Sanitation & Drainage Division",
    "sewage": "Sewerage & Underground Drainage Division",
    "garbage": "Solid Waste Management Division",
    "sanitation": "Public Sanitation Division",
    "streetlight": "Street Lighting & Electrical Wing",
    "road_damage": "Roads & Infrastructure Division",
    "drinking_water": "Drinking Water / Rural Water Supply Division",
    "stagnant_water": "Environmental & Vector-Control Health Wing",
    "public_health": "Public Health Inspection Wing",
}

_CAT_TO_SLUG: dict[str, str] = {
    "garbage": "garbage-collection",
    "drainage": "drainage",
    "sewage": "sewage",
    "road_damage": "road-damage",
    "streetlight": "streetlights",
    "drinking_water": "drinking-water",
    "stagnant_water": "stagnant-water",
    "sanitation": "sanitation",
    "public_health": "public-health-inspection",
}


@router.post(
    "/analyze",
    response_model=VoiceAnalyzeResponse,
    summary="Analyze spoken/typed complaint with Gemini + Agents 2 & 3 (never auto-submits)",
)
async def voice_analyze_complaint(
    payload: VoiceAnalyzeRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> VoiceAnalyzeResponse:
    """Extract structured complaint details for the mandatory citizen confirmation screen."""
    _ = user  # Authenticated user required to protect Gemini quota
    transcript = payload.transcript.strip()
    is_te = any("\u0c00" <= ch <= "\u0c7f" for ch in transcript)
    has_latin = any("a" <= ch.lower() <= "z" for ch in transcript)
    orig_lang: Literal["en", "te", "mixed"] = (
        "mixed" if (is_te and has_latin) else ("te" if is_te else "en")
    )

    llm = GeminiLlmService(settings) if settings.gemini_configured else None
    extracted = run_issue_understanding(transcript, llm_service=llm)
    area_hint = _infer_area_from_text(transcript, payload.area_hint)
    jurisdiction = run_jurisdiction_lookup(
        issues=extracted.issues,
        latitude=payload.latitude,
        longitude=payload.longitude,
        area_hint=area_hint,
    )

    primary_issue = extracted.issues[0] if extracted.issues else None
    primary_cat = primary_issue.category if primary_issue else "general_civic"
    primary_dept = (
        jurisdiction.responsible_departments[0]
        if jurisdiction.responsible_departments
        else None
    )
    dept_code = primary_dept.department_code if primary_dept else 12
    dept_name = (
        primary_dept.department_name if primary_dept else "Panchayat Raj & Rural Development"
    )
    division_note = _DIVISION_BY_CATEGORY.get(primary_cat, "General Civic Services Division")

    severity_map: dict[str, Literal["low", "medium", "high", "critical"]] = {
        "low": "low",
        "medium": "medium",
        "high": "high",
        "critical": "critical",
    }
    sev = severity_map.get(
        primary_issue.severity_indicator if primary_issue else "medium",
        "medium",
    )

    slugs = []
    for iss in extracted.issues:
        slug = _CAT_TO_SLUG.get(iss.category)
        if slug and slug not in slugs:
            slugs.append(slug)

    title_text = (
        primary_issue.description[:120]
        if primary_issue and primary_issue.description
        else transcript[:120]
    )
    desc_en = (
        "; ".join(i.description for i in extracted.issues if i.description)
        if extracted.issues
        else (None if is_te and not has_latin else transcript)
    )
    desc_te = transcript if is_te else None

    return VoiceAnalyzeResponse(
        title=title_text,
        description_en=desc_en or None,
        description_te=desc_te,
        original_transcript=transcript,
        original_language=orig_lang,
        categories=slugs or ["sanitation"],
        issues=[i.model_dump() for i in extracted.issues],
        detected_location=extracted.reported_location or payload.location_hint or None,
        area_classification=jurisdiction.area_classification,
        severity=sev,
        department_code=dept_code,
        department_name=dept_name,
        division_note=division_note,
        mapping_status="provisional",
        analysis_source=extracted.analysis_source,
        needs_citizen_confirmation=True,
    )


@router.post(
    "/converse",
    response_model=VoiceConverseResponse,
    summary="Single-interaction voice-first complaint, consent, mock submission & status endpoint",
)
async def voice_converse(
    payload: VoiceConverseRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    gov_service: GovConnectService = Depends(get_govconnect_service),
) -> VoiceConverseResponse:
    """Power the entire rural citizen voice journey without forms or manual portal visits."""
    session_id = payload.session_id or str(uuid.uuid4())
    session = _CONVERSATIONS.get(session_id)
    if session and session["owner_id"] != str(user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    lang = _detect_reply_lang(
        payload.transcript,
        session["language"] if session else payload.language_code,
    )
    use_te = lang == "te-IN"

    awaiting_consent = bool(session and session.get("stage") == "awaiting_consent")
    awaiting_location = bool(session and session.get("stage") == "needs_location")
    intent = detect_citizen_intent(
        payload.transcript,
        awaiting_consent=awaiting_consent,
        awaiting_location=awaiting_location,
    )

    # 1. Verbal NO / cancel
    if intent == "cancel_no" and session:
        sub_id = session.get("submission_id")
        if sub_id:
            gov_service.record_consent(sub_id, actor_citizen_id=str(user.id), consent_given=False)
        _CONVERSATIONS.pop(session_id, None)
        return VoiceConverseResponse(
            session_id=session_id,
            state="cancelled",
            spoken_text=(
                "సరే, మీ ఫిర్యాదు సమర్పించబడలేదు. మీకు అవసరమైతే మళ్లీ మాట్లాడండి."
                if use_te
                else "Okay, your complaint was cancelled and was not submitted."
            ),
            spoken_language=lang,
            requires_consent=False,
        )

    # 2. Verbal YES / explicit submission consent -> auto-submit mock GOVCONNECT provider!
    if intent == "confirm_yes" and session and session.get("submission_id"):
        sub_id = session["submission_id"]
        gov_service.record_consent(sub_id, actor_citizen_id=str(user.id), consent_given=True)
        result = await gov_service.execute_submission(sub_id, actor_citizen_id=str(user.id))
        ref = result.external_reference_id or "DEMO-PENDING"
        session["stage"] = "submitted_demo"
        session["reference_id"] = ref
        session["provider_code"] = session.get("provider_code")
        session["submitted_at"] = datetime.now(UTC).isoformat()

        spoken_ref = " ".join(list(ref))
        spoken = (
            f"ధన్యవాదాలు! మీ ఫిర్యాదు డెమో పోర్టల్‌లో నమోదు చేయబడింది. "
            f"మీ సిమ్యులేటెడ్ రిఫరెన్స్ సంఖ్య: {ref}. "
            f"ఇది డెమో మాత్రమే — అధికారిక ప్రభుత్వ నమోదు కాదు."
            if use_te
            else (
                f"Thank you! Your complaint has been submitted to the demonstration portal. "
                f"Your simulated reference number is {ref}. "
                f"Note: this is a simulated demo, not an official government submission."
            )
        )
        _ = spoken_ref  # Keep exact readable ref string for TTS clarity
        return VoiceConverseResponse(
            session_id=session_id,
            state="submitted_demo",
            spoken_text=spoken,
            spoken_language=lang,
            requires_consent=False,
            is_simulated=True,
            extracted_issues=session.get("issues", []),
            responsible_department=session.get("department_name"),
            provider_code=session.get("provider_code"),
            submission_id=sub_id,
            reference_id=ref,
            external_status="SUBMITTED — DEMO",
            persisted_to_supabase=False,
        )

    # 3. Voice status check
    if intent == "check_status":
        explicit_ref = extract_demo_reference(payload.transcript)
        target_sub = None
        if explicit_ref:
            for candidate in gov_service._submissions.values():
                if (
                    candidate.citizen_id == str(user.id)
                    and candidate.external_reference_id == explicit_ref
                ):
                    target_sub = candidate
                    break
        elif session and session.get("submission_id"):
            target_sub = gov_service.get_submission(session["submission_id"])
        else:
            # Find citizen's latest submitted mock record
            mine = [
                s
                for s in gov_service._submissions.values()
                if s.citizen_id == str(user.id) and s.external_reference_id
            ]
            if mine:
                target_sub = mine[-1]

        if target_sub is None or not target_sub.external_reference_id:
            return VoiceConverseResponse(
                session_id=session_id,
                state="status_reported",
                spoken_text=(
                    "ప్రస్తుతం మీ పేరుపై నమోదైన ఫిర్యాదు కనిపించలేదు. దయచేసి మీ సమస్యను చెబితే నమోదు చేస్తాను."
                    if use_te
                    else "I could not find a submitted complaint for your account yet."
                ),
                spoken_language=lang,
            )

        statuses = await gov_service.get_complaint_external_status(
            target_sub.complaint_id,
            actor_id=str(user.id),
            is_officer_or_admin=user.role in ("officer", "admin"),
        )
        latest = statuses[0] if statuses else None
        st_label = (
            latest.external_status if latest else (target_sub.external_status or "SUBMITTED — DEMO")
        )
        spoken = (
            f"మీ ఫిర్యాదు సంఖ్య {target_sub.external_reference_id} ప్రస్తుత డెమో స్థితి: {st_label}. "
            f"ఇది సిమ్యులేటెడ్ డెమో అప్‌డేట్ మాత్రమే — అధికారిక ప్రభుత్వ సమాచారం కాదు."
            if use_te
            else (
                f"Your complaint {target_sub.external_reference_id} currently has simulated demo "
                f"status: {st_label}. Note: this is a simulated update, "
                "not official government status."
            )
        )
        return VoiceConverseResponse(
            session_id=session_id,
            state="status_reported",
            spoken_text=spoken,
            spoken_language=lang,
            provider_code=target_sub.provider_code,
            submission_id=target_sub.submission_id,
            reference_id=target_sub.external_reference_id,
            external_status=st_label,
            is_simulated=True,
        )

    # 4. Internal voice knowledge question (zero PDF uploads, zero technical RAG jargon)
    if intent == "ask_service":
        answer, ans_lang, _dept_code, _cat = answer_internal_service_question(
            payload.transcript, preferred_language=lang
        )
        return VoiceConverseResponse(
            session_id=session_id,
            state="knowledge_answered",
            spoken_text=answer,
            spoken_language="te-IN" if ans_lang == "te-IN" else "en-IN",
            is_simulated=False,
        )

    # 5. Complaint report OR follow-up location response -> run 8-agent THOR LangGraph!
    combined_transcript = (
        session["complaint_transcript"]
        if (intent == "provide_location" and session and session.get("complaint_transcript"))
        else payload.transcript
    )
    location_hint = (
        payload.location_hint
        or (payload.transcript if intent == "provide_location" else None)
        or (session.get("location_hint") if session else None)
    )
    area_hint = _infer_area_from_text(
        payload.transcript,
        payload.area_hint
        if payload.area_hint != "unknown"
        else (session.get("area_hint", "unknown") if session else "unknown"),
    )

    llm = GeminiLlmService(settings)
    graph = build_thor_graph(llm_service=llm)
    thread_id = f"voice-{session_id}"
    result = graph.invoke(
        {
            "thread_id": thread_id,
            "run_id": session_id,
            "transcript": combined_transcript,
            "detected_language": lang,
            "latitude": payload.latitude,
            "longitude": payload.longitude,
            "location_hint": location_hint,
            "area_hint": area_hint,
            "request_sandbox_submission": False,
            "trace": [],
        },
        config={"configurable": {"thread_id": thread_id}},
    )

    issues = result.get("issue_extraction", {}).get("issues", [])
    jur = result.get("jurisdiction", {})
    missing = result.get("voice_context", {}).get("missing_fields", [])
    depts = jur.get("responsible_departments", [])
    dept_codes = {int(d["department_code"]) for d in depts} if depts else {12}
    dept_name = depts[0]["department_name"] if depts else "Panchayat Raj & Rural Development"

    # Ask for missing location first if neither GPS nor spoken location exists
    if "location" in missing and not location_hint:
        _CONVERSATIONS[session_id] = {
            "owner_id": str(user.id),
            "language": lang,
            "stage": "needs_location",
            "complaint_transcript": combined_transcript,
            "issues": issues,
            "area_hint": area_hint,
        }
        issue_names = ", ".join(i["category"].replace("_", " ") for i in issues)
        spoken = (
            f"నేను {len(issues)} సమస్యలను గుర్తించాను ({issue_names}). "
            "దయచేసి మీ గ్రామం, వార్డు లేదా వీధి పేరు చెప్పండి — లేదా GPS అనుమతి ఇవ్వండి."
            if use_te
            else (
                f"I identified {len(issues)} issue(s): {issue_names}. "
                "Please tell me your village, ward, or street name, or allow GPS location."
            )
        )
        return VoiceConverseResponse(
            session_id=session_id,
            state="needs_location",
            spoken_text=spoken,
            spoken_language=lang,
            extracted_issues=issues,
            responsible_department=dept_name,
            follow_up_questions=(
                result.get("voice_context", {}).get("follow_up_questions_te", [])
                if use_te
                else result.get("voice_context", {}).get("follow_up_questions_en", [])
            ),
        )

    # Automatically prepare the mock GOVCONNECT submission and ask verbal YES/NO!
    provider_code = _select_mock_provider(area_hint, dept_codes)
    pkg = ComplaintPackage(
        complaint_id=session_id,
        reference_code=f"PV-DRAFT-{session_id[:8].upper()}",
        categories=[str(i["category"]) for i in issues] or ["general_civic"],
        department_code=sorted(dept_codes)[0],
        description_en=combined_transcript if not use_te else None,
        description_te=combined_transcript if use_te else None,
        location_address=location_hint or "Voice-provided location",
        latitude=payload.latitude,
        longitude=payload.longitude,
        area_classification=area_hint,
    )
    prepared = gov_service.prepare_submission(
        provider_code=provider_code,
        package=pkg,
        citizen_id=str(user.id),
    )

    _CONVERSATIONS[session_id] = {
        "owner_id": str(user.id),
        "language": lang,
        "stage": "awaiting_consent",
        "complaint_transcript": combined_transcript,
        "location_hint": location_hint,
        "area_hint": area_hint,
        "issues": issues,
        "department_name": dept_name,
        "provider_code": provider_code,
        "submission_id": prepared.submission_id,
    }

    issue_list = ", ".join(i["category"].replace("_", " ") for i in issues)
    spoken = (
        f"{len(issues)} సమస్యలు గుర్తించబడ్డాయి ({issue_list}). "
        f"లొకేషన్: {location_hint}. సంబంధిత విభాగం: {dept_name}. "
        f"నేను ఫిర్యాదును డెమో పోర్టల్ ({prepared.portal_name}) కోసం సిద్ధం చేశాను. "
        f"ఇప్పుడే సమర్పించమంటారా? దయచేసి అవును లేదా వద్దు అని చెప్పండి."
        if use_te
        else (
            f"I found {len(issues)} issue(s): {issue_list}, at {location_hint}. "
            f"Responsible department: {dept_name}. I prepared your complaint for the "
            f"demo portal ({prepared.portal_name}). Should I submit it now? "
            f"Please say YES or NO."
        )
    )
    return VoiceConverseResponse(
        session_id=session_id,
        state="awaiting_consent",
        spoken_text=spoken,
        spoken_language=lang,
        requires_consent=True,
        is_simulated=True,
        extracted_issues=issues,
        responsible_department=dept_name,
        provider_code=provider_code,
        submission_id=prepared.submission_id,
    )
