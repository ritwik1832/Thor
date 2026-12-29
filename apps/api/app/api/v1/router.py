"""Version 1 API router aggregation."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    agents,
    community,
    complaints,
    demo_control,
    departments,
    govconnect,
    health,
    model_lab,
    monitoring,
    profiles,
    vision,
    voice,
    voice_assistant,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(departments.router)
api_v1_router.include_router(profiles.router)
api_v1_router.include_router(complaints.router)
api_v1_router.include_router(voice.router)
api_v1_router.include_router(voice_assistant.router)
api_v1_router.include_router(agents.router)
api_v1_router.include_router(govconnect.router)
api_v1_router.include_router(community.router)
api_v1_router.include_router(vision.router)
api_v1_router.include_router(monitoring.router)
api_v1_router.include_router(model_lab.router)
api_v1_router.include_router(demo_control.router)
