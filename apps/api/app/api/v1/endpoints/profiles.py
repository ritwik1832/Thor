"""Authenticated citizen/officer profile endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.database import DatabaseError, SupabaseClient, get_supabase_client
from app.core.security import AuthenticatedUser, get_current_user
from app.repositories.profile_repository import ProfileRepository
from app.schemas.profile import ProfileResponse, ProfileUpdateRequest

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.get("/me", response_model=ProfileResponse, summary="Get authenticated user profile")
async def get_my_profile(
    user: AuthenticatedUser = Depends(get_current_user),
    db: SupabaseClient = Depends(get_supabase_client),
) -> ProfileResponse:
    """Return the authenticated user's own profile (enforced by RLS)."""
    try:
        row = await ProfileRepository(db).get_by_id(user.id, user_token=user.access_token)
    except DatabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")
    return ProfileResponse(**row)


@router.patch("/me", response_model=ProfileResponse, summary="Update safe profile fields")
async def update_my_profile(
    payload: ProfileUpdateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: SupabaseClient = Depends(get_supabase_client),
) -> ProfileResponse:
    """Update only safe profile fields; role elevation is rejected by schema, RLS, and trigger."""
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No editable profile fields were provided.",
        )

    try:
        updated = await ProfileRepository(db).update_safe_fields(
            user.id,
            updates,
            user_token=user.access_token,
        )
    except DatabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")
    return ProfileResponse(**updated)
