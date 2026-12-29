"""Hotspot & environmental risk signal aggregation (reuses Agent 5 safety rules)."""

from __future__ import annotations

from app.agents.public_health_risk import run_public_health_risk
from app.agents.schemas import ExtractedIssue
from app.community.schemas import ComplaintCluster


def assess_cluster_health_signals(clusters: list[ComplaintCluster]) -> list[dict]:
    """Evaluate environmental sanitation risk signals across clusters via Agent 5.

    NEVER diagnoses diseases. NEVER declares outbreaks. ALWAYS requires human review.
    """
    flagged: list[dict] = []
    for cl in clusters:
        issue = ExtractedIssue(
            category=cl.category,
            description=(
                f"Cluster of {cl.complaint_count} {cl.category} report(s) in {cl.locality_label}"
            ),
            severity_indicator="high" if cl.complaint_count >= 5 else "medium",
        )
        assessment = run_public_health_risk(
            issues=[issue],
            transcript=issue.description,
        )
        if assessment.triggered:
            flagged.append(
                {
                    "cluster_id": cl.cluster_id,
                    "locality_label": cl.locality_label,
                    "category": cl.category,
                    "report_count": cl.complaint_count,
                    "signals": [s.model_dump() for s in assessment.signals],
                    "is_medical_diagnosis": False,
                    "declares_outbreak": False,
                    "human_review_required": True,
                }
            )
    return flagged
