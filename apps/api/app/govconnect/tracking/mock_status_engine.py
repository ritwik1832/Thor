"""Deterministic mock status progression engine for GOVCONNECT 360 demos."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from app.govconnect.schemas import NormalizedStatusEvent

DEMO_RESPONSE_DISCLAIMER = "SIMULATED DEMO RESPONSE — NOT AN OFFICIAL GOVERNMENT UPDATE."


@dataclass(frozen=True)
class MockLifecycleStep:
    status: str
    message_en: str
    message_te: str


MOCK_STATUS_PIPELINE: tuple[MockLifecycleStep, ...] = (
    MockLifecycleStep(
        status="SUBMITTED — DEMO",
        message_en=(
            "Your complaint has been received by the demonstration portal and queued for review."
        ),
        message_te=("మీ ఫిర్యాదు డెమో ప్రభుత్వ పోర్టల్‌లో నమోదైంది మరియు సమీక్ష కోసం వేచి ఉంది."),
    ),
    MockLifecycleStep(
        status="ACKNOWLEDGED — DEMO",
        message_en=(
            "The demonstration portal has acknowledged your complaint and assigned a tracking ID."
        ),
        message_te="డెమో పోర్టల్ మీ ఫిర్యాదును స్వీకరించి ట్రాకింగ్ సంఖ్యను కేటాయించింది.",
    ),
    MockLifecycleStep(
        status="UNDER REVIEW — DEMO",
        message_en="Simulated desk officers are reviewing the reported civic details.",
        message_te="డెమో అధికారులు మీ ఫిర్యాదు వివరాలను సమీక్షిస్తున్నారు.",
    ),
    MockLifecycleStep(
        status="ASSIGNED TO DEPARTMENT — DEMO",
        message_en=(
            "The demonstration system has assigned this complaint to the simulated department."
        ),
        message_te="ఈ ఫిర్యాదును డెమో విభాగానికి కేటాయించాము.",
    ),
    MockLifecycleStep(
        status="ACTION IN PROGRESS — DEMO",
        message_en="Simulated field action is marked as in progress.",
        message_te="డెమో క్షేత్ర స్థాయి చర్య పురోగతిలో ఉన్నట్లు గుర్తించబడింది.",
    ),
    MockLifecycleStep(
        status="RESOLUTION PROPOSED — DEMO",
        message_en="A simulated resolution has been proposed and awaits verification.",
        message_te="డెమో పరిష్కారం ప్రతిపాదించబడింది; ధృవీకరణ కోసం వేచి ఉంది.",
    ),
    MockLifecycleStep(
        status="CLOSED — DEMO",
        message_en="The simulated demonstration lifecycle for this complaint is now closed.",
        message_te="ఈ ఫిర్యాదు యొక్క డెమో ప్రక్రియ పూర్తయి మూసివేయబడింది.",
    ),
)

DEMO_SCENARIOS: dict[str, dict] = {
    "scenario_a_ack": {
        "id": "scenario_a_ack",
        "title": "Scenario A — Submitted to Acknowledged",
        "target_index": 1,
        "target_status": MOCK_STATUS_PIPELINE[1].status,
        "description": "Advances a demo complaint from submitted to acknowledged.",
        "is_simulated": True,
    },
    "scenario_b_review": {
        "id": "scenario_b_review",
        "title": "Scenario B — Under Review",
        "target_index": 2,
        "target_status": MOCK_STATUS_PIPELINE[2].status,
        "description": "Moves a demo complaint to desk review status.",
        "is_simulated": True,
    },
    "scenario_c_in_progress": {
        "id": "scenario_c_in_progress",
        "title": "Scenario C — Action In Progress",
        "target_index": 4,
        "target_status": MOCK_STATUS_PIPELINE[4].status,
        "description": "Marks a demo complaint as assigned with field action in progress.",
        "is_simulated": True,
    },
    "scenario_d_resolved": {
        "id": "scenario_d_resolved",
        "title": "Scenario D — Simulated Resolution & Closure",
        "target_index": 6,
        "target_status": MOCK_STATUS_PIPELINE[6].status,
        "description": "Completes the simulated demonstration lifecycle through closure.",
        "is_simulated": True,
    },
}


def next_lifecycle_step(current_status: str | None) -> MockLifecycleStep:
    """Return the next simulated status step after `current_status`."""
    if not current_status:
        return MOCK_STATUS_PIPELINE[0]
    for idx, step in enumerate(MOCK_STATUS_PIPELINE):
        if step.status == current_status:
            if idx + 1 < len(MOCK_STATUS_PIPELINE):
                return MOCK_STATUS_PIPELINE[idx + 1]
            return MOCK_STATUS_PIPELINE[-1]
    return MOCK_STATUS_PIPELINE[1]


def step_for_scenario(scenario_id: str) -> MockLifecycleStep:
    """Return target step for a named demo scenario."""
    scenario = DEMO_SCENARIOS.get(scenario_id)
    if not scenario:
        raise ValueError(f"Unknown demo scenario: {scenario_id}")
    return MOCK_STATUS_PIPELINE[scenario["target_index"]]


def build_mock_status_event(
    *,
    provider_code: str,
    external_reference_id: str,
    step: MockLifecycleStep,
) -> NormalizedStatusEvent:
    return NormalizedStatusEvent(
        provider_code=provider_code,
        external_reference_id=external_reference_id,
        external_status=step.status,
        remarks=f"{step.message_en} [{DEMO_RESPONSE_DISCLAIMER}]",
        event_source="mock_progression",
        signature_verified=False,
        is_simulated=True,
        event_timestamp=datetime.now(UTC),
    )
