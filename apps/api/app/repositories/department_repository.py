"""Repository for public civic departments and service catalog records."""

from typing import Any

from app.core.database import SupabaseClient


class DepartmentRepository:
    """Read-only queries for civic department and service reference catalogs."""

    def __init__(self, db: SupabaseClient) -> None:
        self._db = db

    async def list_departments(self, *, active_only: bool = True) -> list[dict[str, Any]]:
        params = {
            "select": (
                "id,code,slug,name_en,name_te,description_en,description_te,"
                "is_provisional,is_active,created_at,updated_at"
            ),
            "order": "code.asc",
        }
        if active_only:
            params["is_active"] = "eq.true"
        return await self._db.select("departments", params=params)

    async def list_services(self, *, active_only: bool = True) -> list[dict[str, Any]]:
        params = {
            "select": (
                "id,code,slug,name_en,name_te,description_en,description_te,"
                "default_department_id,domain_type,default_priority,mapping_status,is_active"
            ),
            "order": "code.asc",
        }
        if active_only:
            params["is_active"] = "eq.true"
        return await self._db.select("service_catalog", params=params)
