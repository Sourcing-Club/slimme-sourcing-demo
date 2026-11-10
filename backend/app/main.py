"""De FastAPI-app.

Starten vanuit backend/:  uvicorn app.main:create_app --factory --reload
De instellingen komen uit .env (zie backend/README.md).
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import __version__
from app.api import health, v1
from app.core.config import Settings, get_settings
from app.core.csrf import OriginCheckMiddleware
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware
from app.db.session import build_engine, build_session_factory
from app.services.auth import LoginThrottle
from app.sources import unknown_source_ids

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    # Bij afsluiten de databaseverbindingen netjes sluiten.
    await app.state.db_engine.dispose()


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    for source_id in unknown_source_ids(settings):
        logger.warning(
            "Onbekende bron in ENABLED_SOURCES",
            extra={"fields": {"event": "config.unknown_source", "source": source_id}},
        )

    app = FastAPI(
        title="Slimme Sourcing API",
        version=__version__,
        description=(
            "Backend van de PoC Slimme Sourcing (NVWA Innovatielab). Zoekt openbare kandidaatprofielen in meerdere "
            "bronnen. Fouten zijn application/problem+json met een correlationId."
        ),
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.db_engine = build_engine(settings)
    app.state.session_factory = build_session_factory(app.state.db_engine)
    app.state.login_throttle = LoginThrottle(settings.login_max_attempts, settings.login_window_minutes * 60)

    register_exception_handlers(app)
    # De laatst toegevoegde middleware draait als eerste: eerst het correlationId, dan de CSRF-controle
    # (zodat ook een geweigerd verzoek een correlationId en een logregel krijgt).
    app.add_middleware(OriginCheckMiddleware, allowed_origins=settings.allowed_origins)
    app.add_middleware(RequestContextMiddleware)
    app.include_router(health.router)
    for router in v1.routers:
        app.include_router(router)
    return app
