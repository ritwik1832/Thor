"""Natural Telugu/English/code-mixed verbal intent & consent parser."""

from __future__ import annotations

import re
from typing import Literal

CitizenIntent = Literal[
    "confirm_yes",
    "cancel_no",
    "check_status",
    "ask_service",
    "report_complaint",
    "provide_location",
]

_DEMO_REF_RE = re.compile(r"\bDEMO-(?:PUR|MEE|CPG|HLT)-\d{4}-\d{6}\b", re.IGNORECASE)

_YES_TOKENS = (
    "yes",
    "yeah",
    "yep",
    "sure",
    "confirm",
    "submit",
    "go ahead",
    "okay",
    "ok",
    "proceed",
    "please submit",
    "అవును",
    "సరే",
    "ఓకే",
    "సమర్పించండి",
    "సమర్పించు",
    "నిర్ధారించండి",
    "నమోదు చేయండి",
)

_NO_TOKENS = (
    "no",
    "nope",
    "cancel",
    "stop",
    "don't submit",
    "do not submit",
    "reject",
    "not now",
    "వద్దు",
    "రద్దు",
    "కాదు",
    "ఆపండి",
)

_STATUS_KEYWORDS = (
    "status",
    "track",
    "progress",
    "where is my complaint",
    "update on my complaint",
    "స్థితి",
    "ట్రాక్",
    "ఏమైంది",
    "ఎక్కడ ఉంది",
    "పురోగతి",
)

_QUESTION_KEYWORDS = (
    "who handles",
    "which department",
    "how do i",
    "what service",
    "tell me about",
    "information about",
    "ఎవరు చూస్తారు",
    "ఏ శాఖ",
    "ఎలా",
    "సమాచారం",
    "బాధ్యత",
)

_PROBLEM_KEYWORDS = (
    "drainage",
    "drain",
    "sewage",
    "garbage",
    "waste",
    "trash",
    "streetlight",
    "street light",
    "lamp",
    "road",
    "pothole",
    "water",
    "stagnant",
    "mosquito",
    "sanitation",
    "health",
    "blocked",
    "overflow",
    "డ్రైనేజీ",
    "మురుగు",
    "చెత్త",
    "వీధి దీప",
    "రోడ్డు",
    "గుంత",
    "తాగునీరు",
    "నిల్వ నీరు",
    "పారిశుధ్యం",
    "ఆరోగ్య",
)


def extract_demo_reference(text: str) -> str | None:
    match = _DEMO_REF_RE.search(text)
    return match.group(0).upper() if match else None


def detect_citizen_intent(
    text: str,
    *,
    awaiting_consent: bool = False,
    awaiting_location: bool = False,
) -> CitizenIntent:
    """Classify citizen speech cleanly without risking false auto-submission."""
    cleaned = text.strip().lower().strip(".!?,;:")

    if awaiting_consent:
        if any(cleaned == tok or cleaned.startswith(f"{tok} ") for tok in _NO_TOKENS):
            return "cancel_no"
        if any(cleaned == tok or cleaned.startswith(f"{tok} ") for tok in _YES_TOKENS):
            return "confirm_yes"

    if extract_demo_reference(text) or any(kw in cleaned for kw in _STATUS_KEYWORDS):
        return "check_status"

    if awaiting_location and not any(kw in cleaned for kw in _PROBLEM_KEYWORDS):
        return "provide_location"

    has_problem = any(kw in cleaned for kw in _PROBLEM_KEYWORDS)
    is_question = "?" in text or any(kw in cleaned for kw in _QUESTION_KEYWORDS)
    if is_question and not any(
        w in cleaned for w in ("blocked", "broken", "not working", "బ్లాక్", "తీసుకెళ్లలేదు", "వెలగడం లేదు")
    ):
        return "ask_service"

    if has_problem:
        return "report_complaint"

    return "ask_service"
