"""Repository for user-scoped complaints, multi-issues, and status timelines."""

from typing import Any
from uuid import UUID

from app.core.database import SupabaseClient

COMPLAINT_SELECT = (
    "id,reference_code,citizen_id,title_en,title_te,description_en,description_te,"
    "original_transcript,original_language,structured_categories,latitude,longitude,"
    "location_address,area_classification,jurisdiction_id,primary_department_id,"
    "source_channel,priority,status,created_at,updated_at"
)

ISSUE_SELECT = (
    "id,complaint_id,issue_number,service_id,department_id,category_label,"
    "summary_en,summary_te,severity,status,is_ai_extracted,extraction_confidence,"
    "created_at,updated_at"
)


class ComplaintRepository:
    """All complaint queries forward the authenticated user's Bearer JWT."""

    def __init__(self, db: SupabaseClient) -> None:
        self._db = db

    async def create_complaint(
        self,
        payload: dict[str, Any],
        *,
        user_token: str,
    ) -> dict[str, Any]:
        rows = await self._db.insert("complaints", payload, user_token=user_token)
        return rows[0]

    async def create_issues(
        self,
        issues: list[dict[str, Any]],
        *,
        user_token: str,
    ) -> list[dict[str, Any]]:
        if not issues:
            return []
        return await self._db.insert("complaint_issues", issues, user_token=user_token)

    async def create_history_event(
        self,
        payload: dict[str, Any],
        *,
        user_token: str,
    ) -> list[dict[str, Any]]:
        return await self._db.insert("complaint_history", payload, user_token=user_token)

    async def list_accessible(
        self,
        *,
        user_token: str,
        limit: int = 25,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        return await self._db.select(
            "complaints",
            params={
                "select": COMPLAINT_SELECT,
                "order": "created_at.desc",
                "limit": str(limit),
                "offset": str(offset),
            },
            user_token=user_token,
        )

    async def get_by_id(
        self,
        complaint_id: UUID,
        *,
        user_token: str,
    ) -> dict[str, Any] | None:
        rows = await self._db.select(
            "complaints",
            params={
                "select": COMPLAINT_SELECT,
                "id": f"eq.{complaint_id}",
                "limit": "1",
            },
            user_token=user_token,
        )
        return rows[0] if rows else None

    async def list_issues(
        self,
        complaint_id: UUID,
        *,
        user_token: str,
    ) -> list[dict[str, Any]]:
        return await self._db.select(
            "complaint_issues",
            params={
                "select": ISSUE_SELECT,
                "complaint_id": f"eq.{complaint_id}",
                "order": "issue_number.asc",
            },
            user_token=user_token,
        )

    async def list_history(
        self,
        complaint_id: UUID,
        *,
        user_token: str,
    ) -> list[dict[str, Any]]:
        return await self._db.select(
            "complaint_history",
            params={
                "select": (
                    "id,complaint_id,actor_type,event_type,from_status,to_status,"
                    "message_en,message_te,is_citizen_visible,created_at"
                ),
                "complaint_id": f"eq.{complaint_id}",
                "order": "created_at.asc",
            },
            user_token=user_token,
        )
