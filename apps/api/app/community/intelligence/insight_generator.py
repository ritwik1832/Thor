"""Evidence-backed community insight generator (zero LLM-invented numbers)."""

from __future__ import annotations

import hashlib

from app.community.intelligence.impact_estimator import estimate_cluster_impact
from app.community.schemas import (
    CommunityInsight,
    ComplaintCluster,
    DuplicateLinkRecord,
    TrendComparison,
)


def _insight_id(kind: str, ref: str, is_sim: bool) -> str:
    digest = hashlib.sha256(f"{kind}:{ref}:{is_sim}".encode()).hexdigest()[:10].upper()
    return f"{'SIM-' if is_sim else ''}INS-{digest}"


def generate_community_insights(
    *,
    clusters: list[ComplaintCluster],
    duplicate_links: list[DuplicateLinkRecord],
    trends: TrendComparison,
    health_signals: list[dict],
) -> list[CommunityInsight]:
    """Generate explainable, bilingual insights strictly from computed metrics."""
    insights: list[CommunityInsight] = []
    is_sim = trends.is_simulated

    for cl in clusters:
        if cl.is_suppressed_for_privacy:
            continue
        impact = estimate_cluster_impact(cl)
        cat_label = cl.category.replace("_", " ")
        insights.append(
            CommunityInsight(
                insight_id=_insight_id("hotspot", cl.cluster_id, is_sim),
                insight_type="hotspot",
                category=cl.category,
                locality_label=cl.locality_label,
                title_en=f"Recurring {cat_label} cluster in {cl.locality_label}",
                title_te=f"{cl.locality_label} లో {cat_label} ఫిర్యాదుల సమూహం",
                explanation_en=(
                    f"Multiple {cat_label} complaints ({cl.complaint_count}) have been reported "
                    f"in {cl.locality_label}, suggesting a possible shared infrastructure issue. "
                    f"{impact}"
                ),
                explanation_te=(
                    f"{cl.locality_label} ప్రాంతంలో {cl.complaint_count} {cat_label} ఫిర్యాదులు "
                    "నమోదయ్యాయి. ఇది ఉమ్మడి మౌలిక సదుపాయాల సమస్యను సూచించవచ్చు. అధికారి సమీక్ష అవసరం."
                ),
                supporting_evidence=[
                    f"Cluster ID: {cl.cluster_id}",
                    f"Projected CRS: {cl.projected_crs} "
                    f"(eps={cl.eps_meters}m, min_samples={cl.min_samples})",
                    f"Distinct reports: {cl.distinct_report_count}",
                ],
                report_count=cl.complaint_count,
                period_start=cl.period_start,
                period_end=cl.period_end,
                confidence=cl.confidence,
                uncertainty_note=(
                    "Proximity clustering indicates potential shared cause; it does not confirm "
                    "identical incidents without field inspection."
                ),
                is_health_signal=cl.has_health_risk_signal,
                is_simulated=is_sim,
            )
        )

    for hs in health_signals:
        insights.append(
            CommunityInsight(
                insight_id=_insight_id("env_risk", hs["cluster_id"], is_sim),
                insight_type="environmental_risk_signal",
                category=hs["category"],
                locality_label=hs["locality_label"],
                title_en=f"Environmental inspection signal: {hs['category'].replace('_', ' ')}",
                title_te=f"పర్యావరణ తనిఖీ సంకేతం: {hs['category'].replace('_', ' ')}",
                explanation_en=(
                    f"Sanitation/water cluster ({hs['report_count']} reports) in "
                    f"{hs['locality_label']} flagged for authorized public-health review. "
                    "This is NOT a medical diagnosis and does NOT declare a disease outbreak."
                ),
                explanation_te=(
                    f"{hs['locality_label']} లోని {hs['report_count']} ఫిర్యాదుల ఆధారంగా "
                    "పారిశుధ్య తనిఖీ సిఫార్సు చేయబడింది. ఇది వైద్య నిర్ధారణ లేదా వ్యాప్తి ప్రకటన కాదు."
                ),
                supporting_evidence=[
                    f"Cluster ID: {hs['cluster_id']}",
                    f"Report count: {hs['report_count']}",
                    "Requires authorized officer review",
                ],
                report_count=hs["report_count"],
                period_start=trends.current_period_start,
                period_end=trends.current_period_end,
                confidence=0.65,
                uncertainty_note=(
                    "Automated sanitation keyword/category screening only; "
                    "field verification required."
                ),
                is_health_signal=True,
                is_simulated=is_sim,
            )
        )

    dup_only = [d for d in duplicate_links if d.relationship_type == "duplicate_report"]
    if dup_only:
        insights.append(
            CommunityInsight(
                insight_id=_insight_id(
                    "duplicate_pattern", f"{len(dup_only)}:{trends.window_days}", is_sim
                ),
                insight_type="duplicate_pattern",
                locality_label="Multiple localities",
                title_en=f"{len(dup_only)} potential duplicate report pair(s) detected",
                title_te=f"{len(dup_only)} సంభావ్య నకిలీ ఫిర్యాదుల జంటలు గుర్తించబడ్డాయి",
                explanation_en=(
                    f"Found {len(dup_only)} complaint pair(s) with high geographic, temporal, and "
                    "description similarity. Original complaints were preserved intact; none were "
                    "auto-merged or deleted."
                ),
                explanation_te=(
                    f"{len(dup_only)} ఫిర్యాదు జంటలు ఒకే రకమైన సమస్యను సూచిస్తున్నాయి. "
                    "అన్ని అసలు ఫిర్యాదులు సురక్షితంగా ఉంచబడ్డాయి — ఏవీ స్వయంచాలకంగా విలీనం చేయబడలేదు."
                ),
                supporting_evidence=[
                    f"{d.source_reference} <-> {d.target_reference} (score {d.similarity_score})"
                    for d in dup_only[:5]
                ],
                report_count=len(dup_only),
                period_start=trends.current_period_start,
                period_end=trends.current_period_end,
                confidence=0.70,
                uncertainty_note=(
                    "Semantic scoring uses lexical fallback until pgvector embedding "
                    "dimensions are confirmed."
                ),
                is_simulated=is_sim,
            )
        )

    if trends.trend_direction == "increasing":
        insights.append(
            CommunityInsight(
                insight_id=_insight_id(
                    "trend_increase", f"{trends.window_days}:{trends.current_count}", is_sim
                ),
                insight_type="trend_increase",
                locality_label="Monitored scope",
                title_en=(
                    f"Complaint volume increased ({trends.current_count} vs "
                    f"{trends.previous_count})"
                ),
                title_te=(
                    f"ఫిర్యాదుల సంఖ్య పెరిగింది ({trends.current_count} vs "
                    f"{trends.previous_count})"
                ),
                explanation_en=(
                    f"Comparing equal {trends.window_days}-day periods shows "
                    f"{trends.current_count} reports vs {trends.previous_count} in the "
                    f"preceding period ({trends.percent_change}% change)."
                ),
                explanation_te=(
                    f"సమాన {trends.window_days}-రోజుల వ్యవధులను పోల్చితే ఫిర్యాదులు "
                    f"{trends.previous_count} నుండి {trends.current_count} కు పెరిగాయి."
                ),
                supporting_evidence=[
                    f"Current {trends.window_days}d observations: {trends.current_count}",
                    f"Previous {trends.window_days}d observations: {trends.previous_count}",
                ],
                report_count=trends.current_count,
                period_start=trends.current_period_start,
                period_end=trends.current_period_end,
                confidence=0.75,
                uncertainty_note=trends.completeness_note,
                is_simulated=is_sim,
            )
        )

    return insights
