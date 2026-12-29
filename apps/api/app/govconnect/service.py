"""External submission store & workflow orchestration service for GOVCONNECT 360."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from app.govconnect.connectors.assisted_portal import record_citizen_official_reference
from app.govconnect.connectors.mock_base import MockGovernmentPortalConnector
from app.govconnect.registry import GovConnectRegistry, get_default_registry
from app.govconnect.schemas import (
    ComplaintPackage,
    ExternalStatusResult,
    NormalizedStatusEvent,
    PortalCapabilities,
    PreparedSubmission,
    SubmissionResult,
)
from app.govconnect.submission.consent import grant_submission_consent
from app.govconnect.submission.dispatcher import SubmissionDispatcher
from app.govconnect.submission.idempotency import build_idempotency_key
from app.govconnect.tracking.mock_status_engine import (
    DEMO_RESPONSE_DISCLAIMER,
    DEMO_SCENARIOS,
    build_mock_status_event,
    next_lifecycle_step,
    step_for_scenario,
)


class GovConnectService:
    """Manages provider discovery, preparation, consent, dispatch & status sync."""

    def __init__(
        self,
        registry: GovConnectRegistry | None = None,
        dispatcher: SubmissionDispatcher | None = None,
    ) -> None:
        self._registry = registry or get_default_registry()
        self._dispatcher = dispatcher or SubmissionDispatcher()
        self._submissions: dict[str, PreparedSubmission] = {}
        self._events: dict[str, list[NormalizedStatusEvent]] = {}

    def list_providers(self) -> list[PortalCapabilities]:
        return [c.get_capabilities() for c in self._registry.list_connectors()]

    def get_provider(self, provider_code: str) -> PortalCapabilities | None:
        connector = self._registry.get(provider_code)
        return connector.get_capabilities() if connector is not None else None

    def list_demo_scenarios(self) -> list[dict]:
        return list(DEMO_SCENARIOS.values())

    def advance_demo_status(
        self,
        submission_id: str,
        *,
        scenario_id: str | None = None,
    ) -> dict:
        prepared = self._submissions.get(submission_id)
        if prepared is None:
            raise KeyError(f"Submission '{submission_id}' not found.")
        if not prepared.is_simulated or not prepared.external_reference_id:
            raise ValueError(
                "Only submitted simulated demo records may be advanced via mock controls."
            )

        step = (
            step_for_scenario(scenario_id)
            if scenario_id
            else next_lifecycle_step(prepared.external_status)
        )
        connector = self._registry.get(prepared.provider_code)
        remarks = f"{step.message_en} [{DEMO_RESPONSE_DISCLAIMER}]"
        if isinstance(connector, MockGovernmentPortalConnector):
            connector.apply_simulated_status(prepared.external_reference_id, step.status, remarks)

        event = build_mock_status_event(
            provider_code=prepared.provider_code,
            external_reference_id=prepared.external_reference_id,
            step=step,
        )
        self._events.setdefault(prepared.external_reference_id, []).append(event)
        updated = prepared.model_copy(
            update={
                "submission_status": "status_synchronized",
                "external_status": step.status,
                "external_remarks": remarks,
                "last_synced_at": event.event_timestamp,
            }
        )
        self._submissions[submission_id] = updated
        return {
            "submission_id": submission_id,
            "external_reference_id": updated.external_reference_id,
            "provider_code": updated.provider_code,
            "status": step.status,
            "message_en": step.message_en,
            "message_te": step.message_te,
            "disclaimer": DEMO_RESPONSE_DISCLAIMER,
            "is_simulated": True,
            "updated_at": event.event_timestamp.isoformat(),
        }

    def reset_demo_state(self) -> dict:
        removed = 0
        for sub_id in [k for k, v in self._submissions.items() if v.is_simulated]:
            del self._submissions[sub_id]
            removed += 1
        for connector in self._registry.list_connectors():
            if isinstance(connector, MockGovernmentPortalConnector):
                connector.reset_state()
        return {"removed_simulated_submissions": removed, "is_simulated": True}

    def prepare_submission(
        self,
        *,
        provider_code: str,
        package: ComplaintPackage,
        citizen_id: str,
    ) -> PreparedSubmission:
        connector = self._registry.get(provider_code)
        if connector is None:
            raise KeyError(f"Unknown GovConnect provider: {provider_code}")

        validation = connector.validate_complaint(package)
        if not validation.valid:
            raise ValueError("; ".join(validation.errors))

        submission_id = str(uuid.uuid4())
        idem_key = build_idempotency_key(package.complaint_id, provider_code, citizen_id)
        prepared = connector.prepare_submission(
            package,
            submission_id=submission_id,
            idempotency_key=idem_key,
            citizen_id=citizen_id,
        )
        self._submissions[submission_id] = prepared
        return prepared

    def get_submission(self, submission_id: str) -> PreparedSubmission | None:
        return self._submissions.get(submission_id)

    def record_consent(
        self,
        submission_id: str,
        *,
        actor_citizen_id: str,
        consent_given: bool,
    ) -> PreparedSubmission:
        prepared = self._submissions.get(submission_id)
        if prepared is None:
            raise KeyError(f"Submission '{submission_id}' not found.")
        updated = grant_submission_consent(
            prepared,
            actor_citizen_id=actor_citizen_id,
            consent_given=consent_given,
        )
        self._submissions[submission_id] = updated
        return updated

    async def execute_submission(
        self,
        submission_id: str,
        *,
        actor_citizen_id: str,
    ) -> SubmissionResult:
        prepared = self._submissions.get(submission_id)
        if prepared is None:
            raise KeyError(f"Submission '{submission_id}' not found.")
        connector = self._registry.get(prepared.provider_code)
        if connector is None:
            raise KeyError(f"Provider '{prepared.provider_code}' not registered.")

        result = await self._dispatcher.execute(
            connector,
            prepared,
            actor_citizen_id=actor_citizen_id,
        )
        self._submissions[submission_id] = prepared.model_copy(
            update={
                "submission_status": result.submission_status,
                "external_reference_id": result.external_reference_id,
                "verification_status": result.verification_status,
                "submitted_at": result.submitted_at,
                "external_remarks": result.message,
            }
        )
        return result

    def record_manual_reference(
        self,
        submission_id: str,
        *,
        actor_citizen_id: str,
        external_reference_id: str,
    ) -> PreparedSubmission:
        prepared = self._submissions.get(submission_id)
        if prepared is None:
            raise KeyError(f"Submission '{submission_id}' not found.")
        if prepared.citizen_id != actor_citizen_id:
            raise PermissionError("Only the owning citizen may attach a portal reference ID.")
        updated = record_citizen_official_reference(
            prepared,
            external_reference_id=external_reference_id,
        )
        self._submissions[submission_id] = updated
        return updated

    async def get_complaint_external_status(
        self,
        complaint_id: str,
        *,
        actor_id: str,
        is_officer_or_admin: bool = False,
    ) -> list[ExternalStatusResult]:
        results: list[ExternalStatusResult] = []
        for sub in self._submissions.values():
            if sub.complaint_id != complaint_id:
                continue
            if not is_officer_or_admin and sub.citizen_id != actor_id:
                continue
            connector = self._registry.get(sub.provider_code)
            if connector is None:
                continue
            status_res = await connector.get_submission_status(sub.external_reference_id)
            results.append(status_res)
        return results

    def process_webhook_event(
        self,
        provider_code: str,
        payload: dict,
        *,
        signature_verified: bool,
    ) -> NormalizedStatusEvent | None:
        connector = self._registry.get(provider_code)
        if connector is None:
            return None
        event = connector.receive_status_event(payload, signature_verified=signature_verified)
        if event is None:
            return None
        self._events.setdefault(event.external_reference_id, []).append(event)
        for sub_id, sub in self._submissions.items():
            if (
                sub.provider_code == provider_code
                and sub.external_reference_id == event.external_reference_id
            ):
                self._submissions[sub_id] = sub.model_copy(
                    update={
                        "submission_status": "status_synchronized",
                        "external_status": event.external_status,
                        "external_remarks": event.remarks,
                        "last_synced_at": datetime.now(UTC),
                    }
                )
        return event


_default_service = GovConnectService()


def get_govconnect_service() -> GovConnectService:
    return _default_service
