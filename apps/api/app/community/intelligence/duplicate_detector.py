"""Multi-factor duplicate & related-incident detector (never auto-merges or deletes).

Combines 5 configurable factors:
  A. Geographic proximity (metric Haversine meters)
  B. Complaint category similarity (Jaccard + related-pair bonus)
  C. Semantic similarity (pgvector cosine embedding if present, else lexical fallback)
  D. Reporting time proximity
  E. Description similarity (token Jaccard including Telugu Unicode)

Explicitly distinguishes:
  - duplicate_report
  - related_incident
  - independent_same_locality
"""

from __future__ import annotations

import math
import re
from datetime import UTC, datetime

from app.community.config import CommunityConfig
from app.community.geography.spatial_queries import haversine_meters
from app.community.schemas import ComplaintRecord, DuplicateLinkRecord, RelationshipType

_TOKEN_RE = re.compile(r"[a-zA-Z0-9\u0C00-\u0C7F]{3,}")
_STOPWORDS = frozenset(
    {"the", "and", "near", "for", "with", "has", "not", "been", "this", "that", "from", "are"}
)

# Civic domain affinity pairs (e.g., drainage <-> sewage often stem from one incident)
_RELATED_CATEGORY_PAIRS: frozenset[frozenset[str]] = frozenset(
    {
        frozenset({"drainage", "sewage"}),
        frozenset({"drainage", "stagnant_water"}),
        frozenset({"sewage", "stagnant_water"}),
        frozenset({"garbage", "sanitation"}),
        frozenset({"sanitation", "public_health"}),
        frozenset({"stagnant_water", "public_health"}),
    }
)


def _tokens(text: str) -> set[str]:
    return {t for t in _TOKEN_RE.findall(text.lower()) if t not in _STOPWORDS}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(x * y for x, y in zip(vec_a, vec_b, strict=True))
    na = math.sqrt(sum(x * x for x in vec_a))
    nb = math.sqrt(sum(y * y for y in vec_b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return max(0.0, min(1.0, dot / (na * nb)))


def _category_similarity(cats_a: list[str], cats_b: list[str]) -> float:
    sa, sb = set(cats_a), set(cats_b)
    if not sa or not sb:
        return 0.0
    base = _jaccard(sa, sb)
    if base > 0:
        return base
    # Check related civic domain pairs
    for ca in sa:
        for cb in sb:
            if frozenset({ca, cb}) in _RELATED_CATEGORY_PAIRS:
                return 0.55
    return 0.0


def score_complaint_pair(
    a: ComplaintRecord,
    b: ComplaintRecord,
    config: CommunityConfig | None = None,
) -> DuplicateLinkRecord:
    """Compute multi-factor similarity & explicit relationship classification."""
    cfg = config or CommunityConfig()
    now = datetime.now(UTC)

    dist: float | None = None
    geo_score = 0.0
    if (
        a.latitude is not None
        and a.longitude is not None
        and b.latitude is not None
        and b.longitude is not None
        and a.location_precision != "LOCATION_UNVERIFIED"
        and b.location_precision != "LOCATION_UNVERIFIED"
    ):
        dist = haversine_meters(a.latitude, a.longitude, b.latitude, b.longitude)
        if dist <= cfg.search_radius_meters:
            geo_score = max(0.0, 1.0 - (dist / cfg.search_radius_meters))

    cat_score = _category_similarity(a.categories, b.categories)
    desc_score = _jaccard(_tokens(a.description), _tokens(b.description))

    semantic_method: str
    if a.embedding and b.embedding and len(a.embedding) == len(b.embedding):
        sem_score = _cosine_similarity(a.embedding, b.embedding)
        semantic_method = "pgvector_cosine"
    else:
        # Honest fallback when pgvector embeddings are deferred / unavailable
        sem_score = min(1.0, 0.65 * desc_score + 0.35 * cat_score)
        semantic_method = "lexical_fallback"

    hours_apart = abs((a.created_at - b.created_at).total_seconds()) / 3600.0
    time_score = (
        max(0.0, 1.0 - (hours_apart / cfg.duplicate_time_window_hours))
        if hours_apart <= cfg.duplicate_time_window_hours
        else 0.0
    )

    combined = (
        cfg.weight_geo * geo_score
        + cfg.weight_category * cat_score
        + cfg.weight_semantic * sem_score
        + cfg.weight_time * time_score
        + cfg.weight_description * desc_score
    )
    combined = round(min(1.0, max(0.0, combined)), 4)

    exact_cat_overlap = bool(set(a.categories) & set(b.categories))
    if combined >= cfg.duplicate_score_threshold and exact_cat_overlap:
        rel: RelationshipType = "duplicate_report"
        reason = "High geographic, temporal, category, and description similarity."
    elif combined >= cfg.related_score_threshold and cat_score > 0.0:
        rel = "related_incident"
        reason = "Potentially related civic incident (shared or linked category nearby)."
    else:
        rel = "independent_same_locality"
        reason = "Nearby complaints involve distinct issues or low textual/temporal similarity."

    if dist is not None:
        reason = f"{reason} Distance: {int(round(dist))}m; {int(round(hours_apart))}h apart."
    else:
        reason = f"{reason} Distance unavailable; {int(round(hours_apart))}h apart."

    return DuplicateLinkRecord(
        source_complaint_id=a.id,
        source_reference=a.reference_code,
        target_complaint_id=b.id,
        target_reference=b.reference_code,
        similarity_score=combined,
        geo_score=round(geo_score, 3),
        category_score=round(cat_score, 3),
        semantic_score=round(sem_score, 3),
        time_score=round(time_score, 3),
        description_score=round(desc_score, 3),
        distance_meters=round(dist, 1) if dist is not None else None,
        relationship_type=rel,
        semantic_method=semantic_method,  # type: ignore[arg-type]
        reason=reason,
        detected_at=now,
        review_status="candidate",
        auto_merged=False,
        is_simulated=a.is_simulated or b.is_simulated,
    )


def detect_duplicate_links(
    complaints: list[ComplaintRecord],
    *,
    config: CommunityConfig | None = None,
    include_independent: bool = False,
) -> list[DuplicateLinkRecord]:
    """Scan pairs within the same simulation dataset and return candidate links."""
    cfg = config or CommunityConfig()
    sim_flags = {c.is_simulated for c in complaints}
    if len(sim_flags) > 1:
        raise ValueError("Cannot mix simulated and live complaints in duplicate detection.")

    links: list[DuplicateLinkRecord] = []
    n = len(complaints)
    for i in range(n):
        for j in range(i + 1, n):
            rec = score_complaint_pair(complaints[i], complaints[j], config=cfg)
            if (
                rec.relationship_type in ("duplicate_report", "related_incident")
                or include_independent
                and rec.distance_meters is not None
                and rec.distance_meters <= cfg.search_radius_meters
            ):
                links.append(rec)

    links.sort(key=lambda lk: lk.similarity_score, reverse=True)
    return links
