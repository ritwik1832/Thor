"""Version 1 API router aggregation."""

from fastapi import APIRouter

from app.api.v1.endpoints import complaints, departments, health, profiles, voice

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(departments.router)
api_v1_router.include_router(profiles.router)
api_v1_router.include_router(complaints.router)
api_v1_router.include_router(voice.router)
