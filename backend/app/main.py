from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.core.database import engine
from app.core.exceptions import (
    BadRequestError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    bad_request_handler,
    forbidden_handler,
    not_found_handler,
    unauthorized_handler,
)
from app.core.middleware import RateLimitMiddleware
from app.core.redis import close_redis, get_redis
from app.routers import agents, auth, chat, cron_jobs, personas, pipelines, reports, secretary, stocks, watchlists, workspaces

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    # Startup
    await get_redis()
    yield
    # Shutdown
    await close_redis()
    await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # CORS
    origins = ["*"] if settings.CORS_ALLOW_ALL else settings.CORS_ORIGINS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Rate limiting
    app.add_middleware(RateLimitMiddleware, calls_per_minute=settings.RATE_LIMIT_PER_MINUTE)

    # Exception handlers
    app.add_exception_handler(NotFoundError, not_found_handler)
    app.add_exception_handler(UnauthorizedError, unauthorized_handler)
    app.add_exception_handler(ForbiddenError, forbidden_handler)
    app.add_exception_handler(BadRequestError, bad_request_handler)

    # Routers
    api_prefix = "/api/v1"
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(stocks.router, prefix=api_prefix)
    app.include_router(watchlists.router, prefix=api_prefix)
    app.include_router(watchlists.alerts_router, prefix=api_prefix)
    app.include_router(reports.router, prefix=api_prefix)
    app.include_router(chat.router, prefix=api_prefix)
    app.include_router(agents.router, prefix=api_prefix)
    app.include_router(personas.router, prefix=api_prefix)
    app.include_router(workspaces.router, prefix=api_prefix)
    app.include_router(pipelines.router, prefix=api_prefix)
    app.include_router(cron_jobs.router, prefix=api_prefix)
    app.include_router(secretary.router, prefix=api_prefix)

    @app.get("/health", tags=["health"])
    async def health_check() -> dict:
        return {"status": "ok", "version": settings.APP_VERSION}

    return app


app = create_app()
