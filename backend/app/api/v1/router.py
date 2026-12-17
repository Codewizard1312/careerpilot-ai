from fastapi import APIRouter

from app.api.v1 import (
    admin,
    chat,
    health,
    jobs,
    profile,
    recommendations,
    resumes,
    tracker,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(profile.router)
api_router.include_router(jobs.router)
api_router.include_router(resumes.router)
api_router.include_router(recommendations.router)
api_router.include_router(tracker.router)
api_router.include_router(chat.router)
api_router.include_router(admin.router)
