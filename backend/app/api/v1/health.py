from datetime import UTC, datetime

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings

router = APIRouter(tags=["Health"])


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    environment: str
    timestamp: str


class ReadyResponse(BaseModel):
    status: str
    database: str
    llm_provider: str
    embedding_provider: str
    timestamp: str


@router.get("/health", response_model=HealthResponse, summary="Liveness check")
async def health_check() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        timestamp=datetime.now(UTC).isoformat(),
    )


@router.get("/ready", response_model=ReadyResponse, summary="Readiness check")
async def readiness_check() -> ReadyResponse:
    settings = get_settings()
    return ReadyResponse(
        status="ready",
        database="configured" if settings.database_url else "unconfigured",
        llm_provider=settings.llm_provider,
        embedding_provider=settings.embedding_provider,
        timestamp=datetime.now(UTC).isoformat(),
    )
