"""FastAPI endpoints for GOVCONNECT 360 provider registry, consent, submission & webhooks."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field

from app.core.security import AuthenticatedUser, get_current_user
from app.govconnect.schemas import (
    ComplaintPackage,
    ExternalStatusResult,
    PortalCapabilities,
    PreparedSubmission,
    SubmissionResult,
)
from app.govconnect.service import GovConnectService, get_govconnect_service
from app.govconnect.submission.consent import ConsentRequiredError
from app.govconnect.submission.dispatcher import CircuitOpenError
from app.govconnect.tracking.webhook_handler import verify_webhook_signature

router = APIRouter(prefix="/govconnect", tags=["govconnect"])


class PrepareSubmissionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider_code: str = Field(min_length=2, max_length=60)
    complaint_package: ComplaintPackage


class ConsentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    consent_given: bool


class ManualReferenceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    external_reference_id: str = Field(min_length=2, max_length=120)


@router.get(
    "/providers",
    response_model=list[PortalCapabilities],
    summary="List GOVCONNECT 360 portals and honest readiness status",
)
async def list_providers(
    service: GovConnectService = Depends(get_govconnect_service),
) -> list[PortalCapabilities]:
    return service.list_providers()


@router.get(
    "/providers/{provider_id}",
    response_model=PortalCapabilities,
    summary="Get capabilities for a single GOVCONNECT 360 provider",
)
async def get_provider(
    provider_id: str,
    service: GovConnectService = Depends(get_govconnect_service),
) -> PortalCapabilities:
    caps = service.get_provider(provider_id)
    if caps is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Provider '{provider_id}' not found.",
        )
    return caps


class AdvanceDemoStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario_id: str | None = Field(default=None, max_length=64)


@router.get(
    "/demo/scenarios",
    summary="List deterministic GOVCONNECT mock status progression scenarios",
)
async def list_demo_scenarios(
    service: GovConnectService = Depends(get_govconnect_service),
) -> list[dict]:
    return service.list_demo_scenarios()


@router.post(
    "/demo/submissions/{submission_id}/advance-status",
    summary="Advance a simulated demo submission to next status (Officer/Admin ONLY)",
)
async def advance_demo_status(
    submission_id: str,
    payload: AdvanceDemoStatusRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    service: GovConnectService = Depends(get_govconnect_service),
) -> dict:
    if user.role not in ("officer", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only authorized officers or administrators may advance demo statuses.",
        )
    try:
        return service.advance_demo_status(submission_id, scenario_id=payload.scenario_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


@router.post(
    "/demo/reset",
    summary="Reset simulated demo submissions and mock counters (Admin ONLY)",
)
async def reset_demo_state(
    user: AuthenticatedUser = Depends(get_current_user),
    service: GovConnectService = Depends(get_govconnect_service),
) -> dict:
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators may reset simulated demo state.",
        )
    return service.reset_demo_state()


@router.post(
    "/prepare-submission",
    response_model=PreparedSubmission,
    status_code=status.HTTP_201_CREATED,
    summary="Prepare a complaint submission package (does NOT submit)",
)
async def prepare_submission(
    payload: PrepareSubmissionRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    service: GovConnectService = Depends(get_govconnect_service),
) -> PreparedSubmission:
    try:
        return service.prepare_submission(
            provider_code=payload.provider_code,
            package=payload.complaint_package,
            citizen_id=str(user.id),
        )
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc


@router.post(
    "/submissions/{submission_id}/consent",
    response_model=PreparedSubmission,
    summary="Record explicit citizen consent for external submission",
)
async def record_consent(
    submission_id: str,
    payload: ConsentRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    service: GovConnectService = Depends(get_govconnect_service),
) -> PreparedSubmission:
    try:
        return service.record_consent(
            submission_id,
            actor_citizen_id=str(user.id),
            consent_given=payload.consent_given,
        )
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConsentRequiredError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


@router.post(
    "/submissions/{submission_id}/execute",
    response_model=SubmissionResult,
    summary="Execute authorized submission (consent & idempotency enforced)",
)
async def execute_submission(
    submission_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    service: GovConnectService = Depends(get_govconnect_service),
) -> SubmissionResult:
    try:
        return await service.execute_submission(submission_id, actor_citizen_id=str(user.id))
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConsentRequiredError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except CircuitOpenError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc


@router.post(
    "/submissions/{submission_id}/manual-reference",
    response_model=PreparedSubmission,
    summary="Attach citizen-provided official portal registration ID (Assisted Mode)",
)
async def attach_manual_reference(
    submission_id: str,
    payload: ManualReferenceRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    service: GovConnectService = Depends(get_govconnect_service),
) -> PreparedSubmission:
    try:
        return service.record_manual_reference(
            submission_id,
            actor_citizen_id=str(user.id),
            external_reference_id=payload.external_reference_id,
        )
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc


@router.get(
    "/submissions/{submission_id}",
    response_model=PreparedSubmission,
    summary="Retrieve prepared submission record",
)
async def get_submission(
    submission_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    service: GovConnectService = Depends(get_govconnect_service),
) -> PreparedSubmission:
    sub = service.get_submission(submission_id)
    if sub is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found.")
    if user.role not in ("officer", "admin") and sub.citizen_id != str(user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    return sub


@router.get(
    "/complaints/{complaint_id}/status",
    response_model=list[ExternalStatusResult],
    summary="Retrieve external tracking status for a complaint",
)
async def get_complaint_external_status(
    complaint_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    service: GovConnectService = Depends(get_govconnect_service),
) -> list[ExternalStatusResult]:
    return await service.get_complaint_external_status(
        complaint_id,
        actor_id=str(user.id),
        is_officer_or_admin=user.role in ("officer", "admin"),
    )


@router.post(
    "/webhooks/{provider}",
    summary="Receive HMAC-SHA256 verified external status event webhook",
)
async def receive_webhook(
    provider: str,
    request: Request,
    x_govconnect_signature: str | None = Header(default=None),
    service: GovConnectService = Depends(get_govconnect_service),
) -> dict:
    raw_body = await request.body()
    # No webhook secret is configured for external government APIs yet;
    # reject unsigned/unverified webhooks strictly (never trust spoofed events).
    verified = verify_webhook_signature(
        secret=None,
        raw_body=raw_body,
        provided_signature=x_govconnect_signature,
    )
    if not verified:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Webhook signature verification failed or webhook secret is not configured.",
        )

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON webhook payload.",
        ) from exc

    event = service.process_webhook_event(provider, payload, signature_verified=True)
    if event is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported event.")
    return event.model_dump(mode="json")
