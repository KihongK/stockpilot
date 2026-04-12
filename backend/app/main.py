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
from app.routers import agents, auth, chat, cron_jobs, internal_tools, personas, pipelines, providers, reports, secretary, skills, stocks, watchlists, workspaces

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    # Startup: register all built-in tools
    import app.tools  # noqa: F401 — triggers @register_tool decorators
    await get_redis()

    # Sync system skills from filesystem to DB (idempotent)
    from app.core.database import async_session_factory
    from agents.runtime.skill_registry import SkillRegistry
    try:
        async with async_session_factory() as session:
            count = await SkillRegistry(session).sync_system_skills()
            await session.commit()
        import logging
        logging.getLogger(__name__).info("Synced %d system skills from filesystem", count)
    except Exception as exc:
        import logging
        logging.getLogger(__name__).warning("Skill sync failed at startup: %s", exc)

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
    # Note: allow_origins=["*"] and allow_credentials=True are mutually exclusive
    # per the CORS spec — browsers reject credentialed requests with wildcard origins.
    if settings.CORS_ALLOW_ALL:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=False,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    else:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.CORS_ORIGINS,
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
    app.include_router(skills.router, prefix=api_prefix)
    app.include_router(providers.router, prefix=api_prefix)
    app.include_router(internal_tools.router, prefix=api_prefix)

    @app.get("/health", tags=["health"])
    async def health_check() -> dict:
        return {"status": "ok", "version": settings.APP_VERSION}

    return app


app = create_app()
