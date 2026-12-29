"""Repository for user-scoped profile access."""

from typing import Any
from uuid import UUID

from app.core.database import SupabaseClient


class ProfileRepository:
    """All profile operations forward the user's JWT so RLS is always enforced."""

    def __init__(self, db: SupabaseClient) -> None:
        self._db = db

    async def get_by_id(self, user_id: UUID, *, user_token: str) -> dict[str, Any] | None:
        rows = await self._db.select(
            "profiles",
            params={
                "select": (
                    "id,full_name,phone,preferred_language,role,is_active,created_at,updated_at"
                ),
                "id": f"eq.{user_id}",
                "limit": "1",
            },
            user_token=user_token,
        )
        return rows[0] if rows else None

    async def update_safe_fields(
        self,
        user_id: UUID,
        updates: dict[str, Any],
        *,
        user_token: str,
    ) -> dict[str, Any] | None:
        rows = await self._db.update(
            "profiles",
            updates,
            params={"id": f"eq.{user_id}"},
            user_token=user_token,
        )
        return rows[0] if rows else None
