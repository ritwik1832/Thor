"""Citizen/user profile request and response schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.entities import SupportedLanguage, UserRole


class ProfileResponse(BaseModel):
    """Authenticated user profile representation."""

    id: UUID
    full_name: str | None = None
    phone: str | None = None
    preferred_language: SupportedLanguage = "en"
    role: UserRole
    is_active: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ProfileUpdateRequest(BaseModel):
    """Safe user-editable profile fields only.

    `extra="forbid"` rejects attempts to inject `role` or `is_active`.
    """

    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, min_length=1, max_length=160)
    phone: str | None = Field(default=None, min_length=7, max_length=24)
    preferred_language: SupportedLanguage | None = None
