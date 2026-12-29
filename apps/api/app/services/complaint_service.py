"""Business logic for complaints, multi-issue creation, and status tracking."""

from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status

from app.core.database import DatabaseError
from app.core.security import AuthenticatedUser
from app.repositories.complaint_repository import ComplaintRepository
from app.schemas.complaint import (
    ComplaintCreateRequest,
    ComplaintHistoryItem,
    ComplaintIssueResponse,
    ComplaintResponse,
    ComplaintStatusResponse,
)


class ComplaintService:
    """Coordinates complaint persistence using user-scoped JWTs so DB RLS applies."""

    def __init__(self, repo: ComplaintRepository) -> None:
        self._repo = repo

    async def create_complaint(
        self,
        payload: ComplaintCreateRequest,
        user: AuthenticatedUser,
    ) -> ComplaintResponse:
        complaint_body = {
            "citizen_id": str(user.id),
            "title_en": payload.title_en,
            "title_te": payload.title_te,
            "description_en": payload.description_en,
            "description_te": payload.description_te,
            "original_transcript": payload.original_transcript,
            "original_language": payload.original_language,
            "structured_categories": payload.structured_categories,
            "latitude": payload.latitude,
            "longitude": payload.longitude,
            "location_address": payload.location_address,
            "area_classification": payload.area_classification,
            "primary_department_id": (
                str(payload.primary_department_id) if payload.primary_department_id else None
            ),
            "source_channel": payload.source_channel,
            "voice_session_id": (
                str(payload.voice_session_id) if payload.voice_session_id else None
            ),
            "status": "submitted",
            "priority": "medium",
        }

        try:
            created = await self._repo.create_complaint(
                complaint_body,
                user_token=user.access_token,
            )
            complaint_id = UUID(str(created["id"]))

            issue_rows = []
            if payload.issues:
                issue_payloads = [
                    {
                        "complaint_id": str(complaint_id),
                        "issue_number": index,
                        "category_label": issue.category_label.strip(),
                        "service_id": str(issue.service_id) if issue.service_id else None,
                        "department_id": (
                            str(issue.department_id) if issue.department_id else None
                        ),
                        "summary_en": issue.summary_en,
                        "summary_te": issue.summary_te,
                        "severity": issue.severity,
                        "status": "open",
                        "is_ai_extracted": False,
                    }
                    for index, issue in enumerate(payload.issues, start=1)
                ]
                issue_rows = await self._repo.create_issues(
                    issue_payloads,
                    user_token=user.access_token,
                )

            await self._repo.create_history_event(
                {
                    "complaint_id": str(complaint_id),
                    "actor_profile_id": str(user.id),
                    "actor_type": "citizen",
                    "event_type": "complaint_submitted",
                    "from_status": None,
                    "to_status": "submitted",
                    "message_en": "Complaint submitted by citizen.",
                    "message_te": "పౌరుని ద్వారా ఫిర్యాదు నమోదు చేయబడింది.",
                    "is_citizen_visible": True,
                },
                user_token=user.access_token,
            )
        except DatabaseError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

        return ComplaintResponse(
            **created,
            issues=[ComplaintIssueResponse(**row) for row in issue_rows],
        )

    async def list_complaints(
        self,
        user: AuthenticatedUser,
        *,
        limit: int = 25,
        offset: int = 0,
    ) -> list[ComplaintResponse]:
        try:
            rows = await self._repo.list_accessible(
                user_token=user.access_token,
                limit=limit,
                offset=offset,
            )
        except DatabaseError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return [ComplaintResponse(**row, issues=[]) for row in rows]

    async def get_complaint(
        self,
        complaint_id: UUID,
        user: AuthenticatedUser,
    ) -> ComplaintResponse:
        try:
            row = await self._repo.get_by_id(complaint_id, user_token=user.access_token)
            if not row:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Complaint not found or access denied.",
                )
            issues = await self._repo.list_issues(complaint_id, user_token=user.access_token)
        except DatabaseError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return ComplaintResponse(
            **row,
            issues=[ComplaintIssueResponse(**issue) for issue in issues],
        )

    async def get_complaint_status(
        self,
        complaint_id: UUID,
        user: AuthenticatedUser,
    ) -> ComplaintStatusResponse:
        try:
            row = await self._repo.get_by_id(complaint_id, user_token=user.access_token)
            if not row:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Complaint not found or access denied.",
                )
            history_rows = await self._repo.list_history(complaint_id, user_token=user.access_token)
        except DatabaseError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

        return ComplaintStatusResponse(
            complaint_id=UUID(str(row["id"])),
            reference_code=row["reference_code"],
            status=row["status"],
            priority=row["priority"],
            jurisdiction_id=row.get("jurisdiction_id"),
            primary_department_id=row.get("primary_department_id"),
            updated_at=row.get("updated_at"),
            history=[ComplaintHistoryItem(**item) for item in history_rows],
        )
