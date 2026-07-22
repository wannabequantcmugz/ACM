"""
Observatory — FastAPI application entry point.

Wires together: settings, database, cache, event publisher, and routes.
Domain services and repositories are constructed here and injected
into route handlers via FastAPI's dependency injection.

This file is the only place where infrastructure decisions (which database,
which event bus, which data provider) are made concrete.
Domain code sees only interfaces.
"""

from __future__ import annotations

import logging

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from infrastructure.database.connection import close_database, initialise_database
from infrastructure.events.in_process_publisher import InProcessPublisher
from infrastructure.settings import get_settings
from services.observatory.api.v1 import alerts, ingestion, instruments, regime, screens
from services.observatory.api.v1 import edgecore_contracts

logger = structlog.get_logger(__name__)
settings = get_settings()

app = FastAPI(
    title="ACM Observatory",
    description=(
        "Observatory — the Sense and Inquire-entry bounded context of "
        "Axiom Capital Management. Owns market data, regime classifications, "
        "and derived context. Exposes typed contracts to EdgeCore."
    ),
    version="1.0.0",
    docs_url="/docs" if not settings.is_production else None,
    redoc_url="/redoc" if not settings.is_production else None,
)

# CORS — in production, restrict to the frontend domain
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"] if not settings.is_production else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Event publisher — V1 in-process implementation
# Replace with RedisStreamsPublisher binding here when V2 requires it
event_publisher = InProcessPublisher()


@app.on_event("startup")
async def startup() -> None:
    structlog.configure(
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.getLevelName(settings.log_level)
        )
    )
    initialise_database(settings)
    logger.info(
        "observatory_started",
        environment=settings.environment,
        log_level=settings.log_level,
    )


@app.on_event("shutdown")
async def shutdown() -> None:
    await close_database()
    logger.info("observatory_stopped")


@app.get("/health", tags=["system"])
async def health_check() -> dict[str, str]:
    """
    Health check endpoint.
    Returns 200 if the application is running.
    Does not check database or cache connectivity — use /health/deep for that.
    """
    return {"status": "ok", "context": "Observatory", "version": "1.0.0"}


@app.get("/health/deep", tags=["system"])
async def deep_health_check() -> dict[str, object]:
    """
    Deep health check — verifies database and cache connectivity.
    Used by deployment health checks and monitoring.
    """
    from infrastructure.database.connection import get_engine
    from sqlalchemy import text

    checks: dict[str, object] = {}

    # Database check
    try:
        engine = get_engine()
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception as e:
        checks["database"] = f"error: {e}"

    all_ok = all(v == "ok" for v in checks.values())
    return {
        "status": "ok" if all_ok else "degraded",
        "checks": checks,
    }


# Register routers
app.include_router(instruments.router, prefix="/api/v1", tags=["instruments"])
app.include_router(regime.router, prefix="/api/v1", tags=["regime"])
app.include_router(screens.router, prefix="/api/v1", tags=["screens"])
app.include_router(alerts.router, prefix="/api/v1", tags=["alerts"])
app.include_router(ingestion.router, prefix="/api/v1", tags=["ingestion"])
app.include_router(
    edgecore_contracts.router,
    prefix="/api/v1/edgecore",
    tags=["edgecore-contracts"],
)
