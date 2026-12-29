"""Guarded submission dispatcher with consent enforcement, idempotency & circuit breaker."""

from __future__ import annotations

import asyncio

from app.govconnect.config import GOVCONNECT_LIMITS
from app.govconnect.connectors.base import GovernmentPortalConnector
from app.govconnect.schemas import PreparedSubmission, SubmissionResult
from app.govconnect.submission.consent import assert_submission_consented
from app.govconnect.submission.idempotency import IdempotencyStore


class CircuitOpenError(RuntimeError):
    """Raised when consecutive failures trip the provider circuit breaker."""


class SubmissionDispatcher:
    """Dispatches authorized submissions strictly enforcing consent and idempotency."""

    def __init__(self, idempotency_store: IdempotencyStore | None = None) -> None:
        self._idempotency = idempotency_store or IdempotencyStore()
        self._failures: dict[str, int] = {}

    async def execute(
        self,
        connector: GovernmentPortalConnector,
        prepared: PreparedSubmission,
        *,
        actor_citizen_id: str,
    ) -> SubmissionResult:
        # 1. Verify citizen ownership & explicit consent
        assert_submission_consented(prepared, actor_citizen_id=actor_citizen_id)

        # 2. Enforce idempotency (prevent duplicate submissions)
        cached = self._idempotency.get(prepared.idempotency_key)
        if cached is not None:
            return SubmissionResult.model_validate(cached)

        code = prepared.provider_code
        if self._failures.get(code, 0) >= GOVCONNECT_LIMITS.circuit_breaker_threshold:
            raise CircuitOpenError(
                f"Provider '{code}' circuit breaker is open after repeated failures."
            )

        # 3. Execute with timeout
        try:
            result = await asyncio.wait_for(
                connector.submit_complaint(prepared),
                timeout=GOVCONNECT_LIMITS.request_timeout_seconds,
            )
            self._failures[code] = 0
        except TimeoutError:
            self._failures[code] = self._failures.get(code, 0) + 1
            return SubmissionResult(
                success=False,
                submission_status="failed",
                verification_status="unverified",
                response_source="dispatcher_timeout",
                message=f"Submission to '{code}' timed out.",
                is_simulated=prepared.is_simulated,
                label=prepared.label,
            )
        except Exception as exc:
            self._failures[code] = self._failures.get(code, 0) + 1
            return SubmissionResult(
                success=False,
                submission_status="failed",
                verification_status="unverified",
                response_source="dispatcher_error",
                message=f"Submission to '{code}' failed ({exc.__class__.__name__}).",
                is_simulated=prepared.is_simulated,
                label=prepared.label,
            )

        # 4. Cache confirmed/assisted results so retries never duplicate
        if result.success or result.submission_status == "awaiting_citizen_action":
            self._idempotency.record(prepared.idempotency_key, result.model_dump(mode="json"))
        return result
