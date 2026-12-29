"""Public civic department and service catalog endpoints."""

from fastapi import APIRouter, Depends, HTTPException

from app.core.database import DatabaseError, SupabaseClient, get_supabase_client
from app.repositories.department_repository import DepartmentRepository
from app.schemas.department import DepartmentResponse, ServiceCatalogResponse

router = APIRouter(prefix="/departments", tags=["departments"])


@router.get("", response_model=list[DepartmentResponse], summary="List active departments")
async def list_departments(
    db: SupabaseClient = Depends(get_supabase_client),
) -> list[DepartmentResponse]:
    """Return active governance departments (10 MA&UD, 12 PR&RD, 25 HM&FW)."""
    try:
        rows = await DepartmentRepository(db).list_departments(active_only=True)
    except DatabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return [DepartmentResponse(**row) for row in rows]


@router.get(
    "/services",
    response_model=list[ServiceCatalogResponse],
    summary="List civic service categories",
)
async def list_services(
    db: SupabaseClient = Depends(get_supabase_client),
) -> list[ServiceCatalogResponse]:
    """Return civic service catalog entries with explicit provisional mapping status."""
    try:
        rows = await DepartmentRepository(db).list_services(active_only=True)
    except DatabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return [ServiceCatalogResponse(**row) for row in rows]
