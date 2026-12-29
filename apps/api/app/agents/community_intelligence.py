"""Agent 4: Community Intelligence Agent — upgraded with Phase 7 geographic AI tools.

Safety guarantees:
- NEVER auto-merges or deletes citizen complaints.
- Projects coordinates into metric UTM CRS before clustering (never EPSG:4326 degrees).
- Separates duplicate_report, related_incident, and independent_same_locality.
"""

from __future__ import annotations

from datetime import UTC, datetime

from app.agents.schemas import (
    CommunityInsightOutput,
    DuplicateCandidate,
    ExistingComplaintSample,
)
from app.community.config import CommunityConfig
from app.community.geography.geographic_clustering import cluster_complaints_dbscan
from app.community.geography.location_validator import validate_location
from app.community.intelligence.duplicate_detector import score_complaint_pair
from app.community.schemas import ComplaintRecord


def run_community_intelligence(
    *,
    description: str,
    categories: list[str],
    latitude: float | None,
    longitude: float | None,
    existing_complaints: list[ExistingComplaintSample] | None = None,
    radius_meters: float = 500.0,
) -> CommunityInsightOutput:
    """Detect candidate duplicates & metric DBSCAN clusters using Phase 7 tools."""
    samples = existing_complaints or []
    now = datetime.now(UTC)
    cfg = CommunityConfig(search_radius_meters=radius_meters)

    loc = validate_location(
        latitude=latitude,
        longitude=longitude,
        location_precision="GPS_VERIFIED"
        if (latitude is not None and longitude is not None)
        else "LOCATION_UNVERIFIED",
        gps_permission_granted=(latitude is not None and longitude is not None),
    )

    incoming = ComplaintRecord(
        id="incoming-draft",
        reference_code="DRAFT",
        description=description,
        categories=categories,
        latitude=loc.latitude,
        longitude=loc.longitude,
        location_precision=loc.location_precision,
        created_at=now,
        is_simulated=False,
    )

    sample_records: list[ComplaintRecord] = []
    candidates: list[DuplicateCandidate] = []

    for sample in samples:
        s_loc = validate_location(
            latitude=sample.latitude,
            longitude=sample.longitude,
            location_precision=(
                "GPS_VERIFIED"
                if (sample.latitude is not None and sample.longitude is not None)
                else "LOCATION_UNVERIFIED"
            ),
            gps_permission_granted=(sample.latitude is not None and sample.longitude is not None),
        )
        rec = ComplaintRecord(
            id=sample.id,
            reference_code=sample.reference_code,
            description=sample.description,
            categories=sample.categories,
            latitude=s_loc.latitude,
            longitude=s_loc.longitude,
            location_precision=s_loc.location_precision,
            created_at=now,
            is_simulated=False,
        )
        sample_records.append(rec)

        scored = score_complaint_pair(incoming, rec, config=cfg)
        if scored.relationship_type in ("duplicate_report", "related_incident"):
            method = (
                "hybrid"
                if (scored.distance_meters is not None and scored.description_score > 0.1)
                else ("geospatial" if scored.distance_meters is not None else "text_similarity")
            )
            candidates.append(
                DuplicateCandidate(
                    complaint_id=sample.id,
                    reference_code=sample.reference_code,
                    similarity_score=scored.similarity_score,
                    distance_meters=scored.distance_meters,
                    method=method,
                    explanation=f"[{scored.relationship_type}] {scored.reason}",
                )
            )

    # Check if incoming + nearby samples form a metric DBSCAN cluster
    clusters, _, _ = cluster_complaints_dbscan(
        [incoming, *sample_records],
        eps_meters=min(radius_meters, 350.0),
        min_samples=3,
        privacy_min_reports=3,
    )
    candidates.sort(key=lambda c: c.similarity_score, reverse=True)
    cluster_detected = bool(clusters) or len(candidates) >= 2

    return CommunityInsightOutput(
        duplicate_candidates=candidates[:5],
        cluster_detected=cluster_detected,
        auto_merged=False,
        insight_summary_en=(
            f"Found {len(candidates)} similar complaint(s) for officer review "
            f"(metric clusters: {len(clusters)}). No complaints were auto-merged."
        ),
        insight_summary_te=(
            f"అధికారి సమీక్ష కోసం {len(candidates)} సంబంధిత ఫిర్యాదులు గుర్తించబడ్డాయి "
            f"(క్లస్టర్లు: {len(clusters)}). ఏ ఫిర్యాదులూ స్వయంచాలకంగా విలీనం చేయబడలేదు."
        ),
    )
