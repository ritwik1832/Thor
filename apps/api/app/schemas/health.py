"""Health check response models."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

IntegrationState = Literal["configured", "not_configured"]
DatabaseState = Literal["not_configured", "reachable", "unreachable"]


class IntegrationReadiness(BaseModel):
    """Honest configuration status of external services (no fake live statuses)."""

    gemini: IntegrationState = Field(description="Google Gemini API key presence.")
    sarvam_voice: IntegrationState = Field(description="Sarvam AI API key presence.")
    supabase: IntegrationState = Field(description="Supabase URL & service-role key presence.")
    database_status: DatabaseState = Field(
        default="not_configured",
        description="Live Supabase REST connectivity state (never faked).",
    )
    government_portals: Literal["not_integrated"] = Field(
        default="not_integrated",
        description="Official government portal connectors are not integrated in Phase 2.",
    )


class HealthResponse(BaseModel):
    """Response payload for GET /health and GET /api/v1/health."""

    status: Literal["ok"] = "ok"
    service: str
    version: str
    environment: str
    phase: str = "phase-2-database-foundation"
    human_approval_required: bool = True
    timestamp: datetime
    integrations: IntegrationReadiness
