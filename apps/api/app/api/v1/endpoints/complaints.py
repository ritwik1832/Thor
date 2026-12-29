"""Authenticated complaint, status timeline, and evidence validation endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.config import Settings, get_settings
from app.core.database import SupabaseClient, get_supabase_client
from app.core.security import AuthenticatedUser, get_current_user
from app.repositories.complaint_repository import ComplaintRepository
from app.schemas.complaint import (
    ComplaintCreateRequest,
    ComplaintResponse,
    ComplaintStatusResponse,
    EvidenceValidationRequest,
    EvidenceValidationResponse,
)
from app.services.complaint_service import ComplaintService
from app.services.evidence_service import validate_evidence_metadata

router = APIRouter(prefix="/complaints", tags=["complaints"])


@router.post(
    "",
    response_model=ComplaintResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a citizen complaint with optional multiple issues",
)
async def create_complaint(
    payload: ComplaintCreateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: SupabaseClient = Depends(get_supabase_client),
) -> ComplaintResponse:
    """Create a complaint owned by the authenticated user (never trusts client citizen_id)."""
    service = ComplaintService(ComplaintRepository(db))
    return await service.create_complaint(payload, user)


@router.get(
    "",
    response_model=list[ComplaintResponse],
    summary="List authorized complaints",
)
async def list_complaints(
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: AuthenticatedUser = Depends(get_current_user),
    db: SupabaseClient = Depends(get_supabase_client),
) -> list[ComplaintResponse]:
    """Return complaints visible to the caller under PostgreSQL RLS."""
    service = ComplaintService(ComplaintRepository(db))
    return await service.list_complaints(user, limit=limit, offset=offset)


@router.get(
    "/{complaint_id}",
    response_model=ComplaintResponse,
    summary="Retrieve a single complaint and its issues",
)
async def get_complaint(
    complaint_id: UUID,
    user: AuthenticatedUser = Depends(get_current_user),
    db: SupabaseClient = Depends(get_supabase_client),
) -> ComplaintResponse:
    """Fetch a single authorized complaint along with its independent issues."""
    service = ComplaintService(ComplaintRepository(db))
    return await service.get_complaint(complaint_id, user)


@router.get(
    "/{complaint_id}/status",
    response_model=ComplaintStatusResponse,
    summary="Retrieve complaint status and timeline",
)
async def get_complaint_status(
    complaint_id: UUID,
    user: AuthenticatedUser = Depends(get_current_user),
    db: SupabaseClient = Depends(get_supabase_client),
) -> ComplaintStatusResponse:
    """Return current complaint status, jurisdiction/department assignment, and visible history."""
    service = ComplaintService(ComplaintRepository(db))
    return await service.get_complaint_status(complaint_id, user)


@router.post(
    "/{complaint_id}/evidence/validate",
    response_model=EvidenceValidationResponse,
    summary="Validate evidence file metadata and compute private Storage path",
)
async def validate_evidence_upload(
    complaint_id: UUID,
    payload: EvidenceValidationRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: SupabaseClient = Depends(get_supabase_client),
    settings: Settings = Depends(get_settings),
) -> EvidenceValidationResponse:
    """Verify complaint access, file type, file size, and role stage before upload."""
    service = ComplaintService(ComplaintRepository(db))
    complaint = await service.get_complaint(complaint_id, user)
    return validate_evidence_metadata(
        payload,
        owner_citizen_id=complaint.citizen_id,
        complaint_id=complaint.id,
        actor_role=user.role,
        max_size_bytes=settings.max_evidence_size_bytes,
        bucket_name=settings.supabase_evidence_bucket,
    )
