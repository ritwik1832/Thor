"""Authentication and authorization dependencies backed by Supabase Auth + profiles."""

from __future__ import annotations

from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from app.core.database import (
    DatabaseError,
    SupabaseClient,
    get_supabase_client,
)
from app.models.entities import UserRole

bearer_scheme = HTTPBearer(auto_error=False)


class AuthenticatedUser(BaseModel):
    """Verified user identity resolved from Supabase Auth + database profile."""

    id: UUID
    email: str | None = None
    role: UserRole
    is_active: bool = True
    access_token: str


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: SupabaseClient = Depends(get_supabase_client),
) -> AuthenticatedUser:
    """Verify Bearer token via Supabase Auth and load trusted role from `public.profiles`.

    Never trusts roles stored in editable JWT user_metadata.
    """
    if not credentials or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials.strip()
    try:
        auth_user = await db.get_auth_user(token)
        user_id = UUID(str(auth_user["id"]))

        # Fetch trusted role from public.profiles using the user's own scoped JWT
        rows = await db.select(
            "profiles",
            params={
                "select": "id,role,is_active",
                "id": f"eq.{user_id}",
                "limit": "1",
            },
            user_token=token,
        )
    except DatabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user identifier in authentication response.",
        ) from exc

    if not rows:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Authenticated user profile not found or inaccessible.",
        )

    profile = rows[0]
    if not profile.get("is_active", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )

    role_value = profile.get("role", "citizen")
    if role_value not in ("citizen", "officer", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unsupported account role.",
        )

    return AuthenticatedUser(
        id=user_id,
        email=auth_user.get("email"),
        role=role_value,
        is_active=True,
        access_token=token,
    )
