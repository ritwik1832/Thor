"""Agent 6: Action Planning Agent — prepares recommended actions (never official orders)."""

from __future__ import annotations

from app.agents.schemas import (
    ActionPlanOutput,
    HealthRiskOutput,
    JurisdictionOutput,
    RecommendedAction,
    SeverityLevel,
)


def run_action_planning(
    *,
    jurisdiction: JurisdictionOutput,
    health_risk: HealthRiskOutput,
) -> ActionPlanOutput:
    """Prepare coordinated draft actions strictly requiring human officer approval."""
    actions: list[RecommendedAction] = []
    has_drain_or_sewage = any(
        d.category in ("drainage", "sewage") for d in jurisdiction.responsible_departments
    )

    for dept in jurisdiction.responsible_departments:
        deps: list[str] = []
        priority: SeverityLevel = "medium"
        if dept.category in ("drainage", "sewage", "drinking_water", "stagnant_water"):
            priority = "high"
        if dept.category in ("stagnant_water", "public_health") and has_drain_or_sewage:
            deps.append("drainage_clearance_recommended_first")

        actions.append(
            RecommendedAction(
                department_code=dept.department_code,
                department_name=dept.department_name,
                category=dept.category,
                title_en=f"Review and dispatch field check for {dept.category.replace('_', ' ')}",
                title_te=f"{dept.category.replace('_', ' ')} సమస్యపై అధికారి తనిఖీ సిఫార్సు",
                priority=priority,
                depends_on=deps,
                status="ai_recommendation",
                approval_required=True,
                officially_issued=False,
            )
        )

    if health_risk.inspection_recommended and not any(a.department_code == 25 for a in actions):
        actions.append(
            RecommendedAction(
                department_code=25,
                department_name="Health, Medical & Family Welfare",
                category="public_health_inspection",
                title_en="Schedule human public-health sanitation review",
                title_te="ప్రజారోగ్య పారిశుధ్య తనిఖీ కోసం అధికారి సమీక్ష",
                priority="high",
                depends_on=["drainage_clearance_recommended_first"] if has_drain_or_sewage else [],
                status="ai_recommendation",
                approval_required=True,
                officially_issued=False,
            )
        )

    return ActionPlanOutput(
        recommended_actions=actions,
        coordination_summary_en=(
            f"Prepared {len(actions)} recommended action(s). "
            "All work orders require explicit human officer approval before issuance."
        ),
        coordination_summary_te=(
            f"{len(actions)} సిఫార్సు చర్యలు సిద్ధం చేయబడ్డాయి. అధికారిక జారీకి ముందు మానవ అధికారి ఆమోదం తప్పనిసరి."
        ),
        requires_human_officer_approval=True,
    )
