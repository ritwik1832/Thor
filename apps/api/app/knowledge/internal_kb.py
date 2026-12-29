"""Internal admin-maintained civic knowledge engine (hidden behind voice assistant).

Citizens never upload or read government circulars/PDFs directly. This module
provides plain-language English & Telugu answers sourced from internal verified
or provisional service guidelines.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class InternalKnowledgeEntry:
    id: str
    keywords: tuple[str, ...]
    title_en: str
    answer_en: str
    answer_te: str
    department_code: int
    suggested_category: str | None = None


_INTERNAL_KNOWLEDGE_BASE: tuple[InternalKnowledgeEntry, ...] = (
    InternalKnowledgeEntry(
        id="kb-drainage-sewage",
        keywords=("drainage", "drain", "sewage", "manhole", "డ్రైనేజీ", "మురుగు"),
        title_en="Drainage & Sewage Support",
        answer_en=(
            "Blocked drains and sewage overflow are handled by your Municipal Administration "
            "in towns or Gram Panchayat in villages. You can just tell me the problem and "
            "your village or street name, and I will prepare the complaint for you."
        ),
        answer_te=(
            "డ్రైనేజీ అడ్డంకులు మరియు మురుగునీటి సమస్యలను పట్టణాల్లో మున్సిపల్ శాఖ, "
            "గ్రామాల్లో పంచాయతీ రాజ్ శాఖ చూసుకుంటాయి. మీ సమస్య మరియు వీధి లేదా గ్రామం పేరు చెబితే "
            "నేనే ఫిర్యాదు సిద్ధం చేస్తాను."
        ),
        department_code=10,
        suggested_category="drainage",
    ),
    InternalKnowledgeEntry(
        id="kb-garbage",
        keywords=("garbage", "waste", "trash", "sanitation", "చెత్త", "పారిశుధ్యం"),
        title_en="Garbage & Sanitation",
        answer_en=(
            "Missed garbage collection and street cleaning are managed by local sanitation teams. "
            "Tell me how many days the garbage has not been picked up and your location "
            "to file a report."
        ),
        answer_te=(
            "చెత్త సేకరణ మరియు పారిశుధ్య పనులను స్థానిక పారిశుధ్య విభాగం చూసుకుంటుంది. "
            "ఎన్ని రోజులుగా చెత్త తీసుకెళ్లలేదు మరియు మీ ప్రాంతం పేరు చెబితే ఫిర్యాదు నమోదు చేస్తాను."
        ),
        department_code=10,
        suggested_category="garbage",
    ),
    InternalKnowledgeEntry(
        id="kb-drinking-water",
        keywords=("water", "drinking", "tap", "borewell", "నీరు", "తాగునీరు"),
        title_en="Drinking Water Supply",
        answer_en=(
            "Drinking water interruptions and pipeline leaks are routed to the rural or urban "
            "water supply department. Share your village or ward and I can register the issue."
        ),
        answer_te=(
            "తాగునీటి సరఫరా అంతరాయాలు మరియు పైప్‌లైన్ లీకేజీలను సంబంధిత తాగునీటి శాఖకు పంపుతాము. "
            "మీ గ్రామం లేదా వార్డు పేరు చెబితే నేనే ఫిర్యాదు సిద్ధం చేస్తాను."
        ),
        department_code=12,
        suggested_category="drinking_water",
    ),
    InternalKnowledgeEntry(
        id="kb-health-stagnant",
        keywords=("health", "stagnant", "mosquito", "fever", "ఆరోగ్యం", "నిల్వ నీరు", "దోమ"),
        title_en="Public Health & Stagnant Water",
        answer_en=(
            "Stagnant water and sanitation risks can be flagged for a Public Health Department "
            "inspection. Note that this service requests human official review and does not "
            "provide medical diagnoses."
        ),
        answer_te=(
            "నిల్వ నీరు మరియు పారిశుధ్య ప్రమాదాల కోసం ప్రజారోగ్య శాఖ తనిఖీ అభ్యర్థన నమోదు చేయవచ్చు. "
            "ఇది అధికారి తనిఖీ కోసం మాత్రమే — వైద్య నిర్ధారణ కాదు."
        ),
        department_code=25,
        suggested_category="stagnant_water",
    ),
    InternalKnowledgeEntry(
        id="kb-streetlight-road",
        keywords=("streetlight", "lamp", "light", "road", "pothole", "వీధి దీప", "రోడ్డు", "గుంత"),
        title_en="Streetlights & Roads",
        answer_en=(
            "Non-working streetlights and road damage are routed to Municipal or Panchayat Raj "
            "engineering teams. Just tell me the landmark and I will prepare the report."
        ),
        answer_te=(
            "పని చేయని వీధి దీపాలు మరియు రోడ్ల నష్టాన్ని మున్సిపల్ లేదా పంచాయతీ రాజ్ శాఖలకు పంపుతాము. "
            "మీ సమీప గుర్తు చెబితే ఫిర్యాదు సిద్ధం చేస్తాను."
        ),
        department_code=10,
        suggested_category="streetlight",
    ),
)


def answer_internal_service_question(
    question: str,
    *,
    preferred_language: str = "te-IN",
) -> tuple[str, str, int | None, str | None]:
    """Return a plain-language (answer_text, lang, dept_code, category) from internal knowledge."""
    low = question.lower()
    use_te = preferred_language == "te-IN" or any("\u0c00" <= ch <= "\u0c7f" for ch in question)
    lang = "te-IN" if use_te else "en-IN"

    best_entry: InternalKnowledgeEntry | None = None
    best_score = 0
    for entry in _INTERNAL_KNOWLEDGE_BASE:
        score = sum(1 for kw in entry.keywords if kw in low)
        if score > best_score:
            best_score = score
            best_entry = entry

    if best_entry is not None:
        return (
            best_entry.answer_te if use_te else best_entry.answer_en,
            lang,
            best_entry.department_code,
            best_entry.suggested_category,
        )

    if use_te:
        return (
            "మీరు డ్రైనేజీ, చెత్త, తాగునీరు, వీధి దీపాలు, రోడ్లు లేదా ప్రజారోగ్య సమస్యలను "
            "తెలుగు లేదా ఇంగ్లీష్‌లో మాట్లాడి తెలియజేయవచ్చు. నేను ఫిర్యాదు సిద్ధం చేసి మీ అనుమతి తర్వాత నమోదు చేస్తాను.",
            lang,
            None,
            None,
        )
    return (
        "You can simply tell me about drainage, garbage, drinking water, streetlights, roads, "
        "or public-health issues by voice. I will prepare the complaint and ask before submitting.",
        lang,
        None,
        None,
    )
