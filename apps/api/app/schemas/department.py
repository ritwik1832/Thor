"""Department and civic service catalog response schemas."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class DepartmentResponse(BaseModel):
    """Public department reference record."""

    id: UUID
    code: int
    slug: str
    name_en: str
    name_te: str
    description_en: str | None = None
    description_te: str | None = None
    is_provisional: bool
    is_active: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ServiceCatalogResponse(BaseModel):
    """Public civic service category record (mapping_status marks provisional entries)."""

    id: UUID
    code: str
    slug: str
    name_en: str
    name_te: str
    description_en: str | None = None
    description_te: str | None = None
    default_department_id: UUID
    domain_type: Literal["urban", "rural", "public_health", "cross_cutting"]
    default_priority: Literal["low", "medium", "high", "critical"]
    mapping_status: Literal["verified", "provisional", "demonstration"]
    is_active: bool
