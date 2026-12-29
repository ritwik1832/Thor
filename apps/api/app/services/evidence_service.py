"""Evidence file validation and safe private storage path construction."""

from __future__ import annotations

import re
import uuid
from pathlib import PurePosixPath
from uuid import UUID

from fastapi import HTTPException, status

from app.models.entities import (
    ALLOWED_EVIDENCE_MIME_TYPES,
    EVIDENCE_BUCKET_NAME,
    MAX_EVIDENCE_SIZE_BYTES,
    MIME_EXTENSION_MAP,
    EvidenceStage,
    UserRole,
)
from app.schemas.complaint import EvidenceValidationRequest, EvidenceValidationResponse

_SAFE_STEM_RE = re.compile(r"[^a-zA-Z0-9_-]+")


def sanitize_filename_stem(filename: str) -> str:
    """Strip directory traversal segments and unsafe characters from a filename."""
    basename = PurePosixPath(filename.replace("\\", "/")).name
    stem = PurePosixPath(basename).stem
    cleaned = _SAFE_STEM_RE.sub("-", stem).strip("-_")
    return (cleaned or "evidence")[:48]


def validate_evidence_metadata(
    payload: EvidenceValidationRequest,
    *,
    owner_citizen_id: UUID,
    complaint_id: UUID,
    actor_role: UserRole,
    max_size_bytes: int = MAX_EVIDENCE_SIZE_BYTES,
    bucket_name: str = EVIDENCE_BUCKET_NAME,
) -> EvidenceValidationResponse:
    """Validate evidence file type, size, role-stage rules, and build private storage path."""
    mime = payload.mime_type.strip().lower()
    if mime not in ALLOWED_EVIDENCE_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"Unsupported file type '{payload.mime_type}'. "
                f"Allowed types: {', '.join(sorted(ALLOWED_EVIDENCE_MIME_TYPES))}."
            ),
        )

    if payload.file_size_bytes > max_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File size exceeds maximum allowed limit of {max_size_bytes} bytes (10 MiB).",
        )

    stage: EvidenceStage = payload.evidence_stage
    if actor_role == "citizen" and stage not in ("before", "supporting"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Citizens may only upload 'before' or 'supporting' evidence files.",
        )

    safe_stem = sanitize_filename_stem(payload.filename)
    extension = MIME_EXTENSION_MAP[mime]
    unique_id = uuid.uuid4().hex[:12]
    storage_path = f"{owner_citizen_id}/{complaint_id}/{stage}/{unique_id}-{safe_stem}{extension}"

    return EvidenceValidationResponse(
        bucket=bucket_name,
        storage_path=storage_path,
        evidence_stage=stage,
        mime_type=mime,
        file_size_bytes=payload.file_size_bytes,
        is_public=False,
    )
