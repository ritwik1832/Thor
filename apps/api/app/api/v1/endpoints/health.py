"""Health check endpoints for liveness and honest integration readiness."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.core.database import SupabaseClient
from app.schemas.health import HealthResponse, IntegrationReadiness

router = APIRouter(tags=["health"])


async def build_health_response(settings: Settings) -> HealthResponse:
    """Construct the health payload from current runtime settings and live DB probe."""
    database_status = "not_configured"
    if settings.supabase_configured:
        database_status = await SupabaseClient(settings).check_connectivity()

    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=datetime.now(UTC),
        integrations=IntegrationReadiness(
            gemini="configured" if settings.gemini_configured else "not_configured",
            sarvam_voice="configured" if settings.sarvam_configured else "not_configured",
            supabase="configured" if settings.supabase_configured else "not_configured",
            database_status=database_status,
            government_portals="not_integrated",
        ),
    )


@router.get("/health", response_model=HealthResponse, summary="Service health check")
async def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return service liveness metadata and honest external integration readiness."""
    return await build_health_response(settings)
