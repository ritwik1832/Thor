"""Agent 8: Government Integration Agent — selects verified GovConnect 360 destinations."""

from __future__ import annotations

from app.agents.schemas import (
    GovDestinationOutput,
    GovDestinationRecommendation,
    JurisdictionOutput,
)
from app.govconnect.registry import GovConnectRegistry, get_default_registry


def run_government_destination_selection(
    *,
    jurisdiction: JurisdictionOutput,
    include_sandbox: bool = False,
    registry: GovConnectRegistry | None = None,
) -> GovDestinationOutput:
    """Match departments & area classification to verified GovConnect connectors.

    Never invents external endpoints or registration IDs.
    """
    reg = registry or get_default_registry()
    dept_codes = {d.department_code for d in jurisdiction.responsible_departments}
    cats = [d.category for d in jurisdiction.responsible_departments]

    destinations: list[GovDestinationRecommendation] = []
    for connector in reg.list_connectors():
        caps = connector.get_capabilities()
        if caps.provider_code == "sandbox" and not include_sandbox:
            continue
        matched_depts = dept_codes & set(caps.supported_department_codes)
        if not matched_depts and caps.provider_code != "sandbox":
            continue

        # Prefer Puramithra for urban (Dept 10), MeeKosam for rural (Dept 12)
        reason = (
            f"Matches department code(s) {sorted(matched_depts)} via {caps.integration_mode} mode."
            if matched_depts
            else "SIMULATED DEMO — NOT SUBMITTED TO GOVERNMENT."
        )
        destinations.append(
            GovDestinationRecommendation(
                provider_code=caps.provider_code,
                portal_name=caps.provider_name,
                official_url=caps.official_portal_url,
                integration_mode=caps.integration_mode,
                readiness_status=caps.readiness_status,
                categories=cats,
                eligible=True,
                reason=reason,
            )
        )

    return GovDestinationOutput(
        destinations=destinations,
        requires_citizen_consent=True,
        external_reference_id=None,
        submitted=False,
    )
