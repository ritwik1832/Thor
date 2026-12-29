"""Agent 4: Community Intelligence Agent — duplicate & cluster detection (never auto-merges)."""

from __future__ import annotations

import math
import re

from app.agents.schemas import (
    CommunityInsightOutput,
    DuplicateCandidate,
    ExistingComplaintSample,
)

_TOKEN_RE = re.compile(r"[a-zA-Z0-9\u0C00-\u0C7F]{3,}")


def _haversine_meters(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _jaccard_similarity(text_a: str, text_b: str) -> float:
    ta = set(_TOKEN_RE.findall(text_a.lower()))
    tb = set(_TOKEN_RE.findall(text_b.lower()))
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def run_community_intelligence(
    *,
    description: str,
    categories: list[str],
    latitude: float | None,
    longitude: float | None,
    existing_complaints: list[ExistingComplaintSample] | None = None,
    radius_meters: float = 500.0,
) -> CommunityInsightOutput:
    """Detect candidate duplicates & clusters using geospatial + lexical similarity."""
    samples = existing_complaints or []
    candidates: list[DuplicateCandidate] = []
    cat_set = set(categories)

    for sample in samples:
        dist: float | None = None
        geo_score = 0.0
        if (
            latitude is not None
            and longitude is not None
            and sample.latitude is not None
            and sample.longitude is not None
        ):
            dist = _haversine_meters(latitude, longitude, sample.latitude, sample.longitude)
            if dist <= radius_meters:
                geo_score = max(0.0, 1.0 - (dist / radius_meters))

        text_score = _jaccard_similarity(description, sample.description)
        cat_overlap = (
            len(cat_set & set(sample.categories)) / max(1, len(cat_set | set(sample.categories)))
            if cat_set and sample.categories
            else 0.0
        )
        combined = min(1.0, (0.45 * text_score) + (0.35 * geo_score) + (0.20 * cat_overlap))

        if combined >= 0.35 or (dist is not None and dist <= 250.0 and cat_overlap > 0):
            method = (
                "hybrid"
                if (dist is not None and text_score > 0.1)
                else ("geospatial" if dist is not None else "text_similarity")
            )
            dist_note = f"{int(round(dist))}m away" if dist is not None else "distance unavailable"
            candidates.append(
                DuplicateCandidate(
                    complaint_id=sample.id,
                    reference_code=sample.reference_code,
                    similarity_score=round(combined, 3),
                    distance_meters=round(dist, 1) if dist is not None else None,
                    method=method,
                    explanation=f"Related issue ({dist_note}, text similarity {text_score:.2f}).",
                )
            )

    candidates.sort(key=lambda c: c.similarity_score, reverse=True)
    cluster = len(candidates) >= 2
    return CommunityInsightOutput(
        duplicate_candidates=candidates[:5],
        cluster_detected=cluster,
        auto_merged=False,
        insight_summary_en=(
            f"Found {len(candidates)} similar complaint(s) for officer review. "
            "No complaints were auto-merged."
        ),
        insight_summary_te=(
            f"అధికారి సమీక్ష కోసం {len(candidates)} సంబంధిత ఫిర్యాదులు గుర్తించబడ్డాయి. "
            "ఏ ఫిర్యాదులూ స్వయంచాలకంగా విలీనం చేయబడలేదు."
        ),
    )
