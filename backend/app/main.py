import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, request_id_ctx
from app.core.rate_limit import enforce_rate_limit

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger("careerpilot.http")


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("Starting CareerPilot AI API (%s)", settings.environment)
    yield
    logger.info("Shutting down CareerPilot AI API")


def create_app() -> FastAPI:
    app = FastAPI(
        title="CareerPilot AI API",
        version=settings.app_version,
        description="Production-oriented conversational AI career discovery platform API.",
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def request_context_middleware(request: Request, call_next) -> Response:
        req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        token = request_id_ctx.set(req_id)
        start = time.perf_counter()
        try:
            if not request.url.path.endswith("/health"):
                enforce_rate_limit(request, settings.rate_limit_requests_per_minute, scope="api")
            response = await call_next(request)
            response.headers["X-Request-ID"] = req_id
            elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
            logger.info("%s %s -> %s (%sms)", request.method, request.url.path, response.status_code, elapsed_ms)
            return response
        finally:
            request_id_ctx.reset(token)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID", "X-Dev-User-Id", "X-Dev-User-Email"],
        expose_headers=["X-Request-ID"],
    )

    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
