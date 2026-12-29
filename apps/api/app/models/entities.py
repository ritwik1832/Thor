"""Literal types and domain constants mirroring PostgreSQL CHECK constraints."""

from typing import Literal

SupportedLanguage = Literal["en", "te"]
TranscriptLanguage = Literal["en", "te", "mixed"]
UserRole = Literal["citizen", "officer", "admin"]

AreaClassification = Literal["urban", "rural", "unknown"]
SourceChannel = Literal["web", "voice", "officer_assisted", "api"]
PriorityLevel = Literal["low", "medium", "high", "critical"]

ComplaintStatus = Literal[
    "submitted",
    "triaged",
    "assigned",
    "in_progress",
    "awaiting_approval",
    "resolved",
    "closed",
    "rejected",
    "duplicate",
]

IssueStatus = Literal[
    "open",
    "triaged",
    "assigned",
    "in_progress",
    "resolved",
    "closed",
    "rejected",
]

EvidenceStage = Literal["before", "after", "supporting", "inspection"]

ALLOWED_EVIDENCE_MIME_TYPES: frozenset[str] = frozenset(
    {
        "image/jpeg",
        "image/png",
        "image/webp",
        "application/pdf",
    }
)

MIME_EXTENSION_MAP: dict[str, str] = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
}

MAX_EVIDENCE_SIZE_BYTES = 10_485_760  # 10 MiB
EVIDENCE_BUCKET_NAME = "complaint-evidence"
