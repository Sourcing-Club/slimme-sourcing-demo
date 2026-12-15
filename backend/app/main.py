"""De FastAPI-app.

Starten vanuit backend/:  uvicorn app.main:create_app --factory --reload
De instellingen komen uit .env (zie backend/README.md).
"""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from datetime import timedelta

import httpx2
from fastapi import FastAPI

from app import __version__
from app.ai.kev import KevMatcher
from app.ai.openwebui import OpenWebUIClient
from app.api import health, v1
from app.core.body_limit import BodySizeLimitMiddleware
from app.core.config import Settings, get_settings
from app.core.csrf import OriginCheckMiddleware
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware
from app.db.session import build_engine, build_session_factory
from app.services.auth import LoginThrottle
from app.services.cache import SourceCache
from app.services.error_log import ErrorLog
from app.services.http import build_http_client
from app.services.matching import Matcher, NullMatcher
from app.services.rate_limit import RateLimiters
from app.services.retention import retention_loop
from app.services.searches import SearchJobs, SearchRuntime, recover_interrupted
from app.services.source_health import SourceHealth
from app.services.vacancy_analyses import VacancyAnalyses
from app.sources import unknown_source_ids
from app.sources.base import SearchContext

logger = logging.getLogger(__name__)


def build_matcher(settings: Settings, http: httpx2.AsyncClient, limiters: RateLimiters) -> Matcher:
    """Kev als KEV_URL is ingesteld, anders niemand (de matching staat uit)."""
    if settings.kev_url:
        return KevMatcher(settings, http, limiters.get("kev"))
    return NullMatcher()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    state = app.state
    async with build_http_client(transport=state.http_transport) as http:
        state.search_runtime = SearchRuntime(
            settings=state.settings,
            session_factory=state.session_factory,
            context=SearchContext(settings=state.settings, http=http, limiters=state.rate_limiters),
            cache=SourceCache(state.session_factory, timedelta(days=state.settings.cache_ttl_days)),
            jobs=SearchJobs(),
            error_log=state.error_log,
            # Kandidaten beoordelen op de eisen uit het zoekprofiel. Zonder KEV_URL niemand: de AI-velden blijven leeg.
            matcher=build_matcher(state.settings, http, state.rate_limiters),
        )
        # Het lokale taalmodel (staat uit tot AI_ENABLED=true) en de analyses van vacatures die nog lopen.
        state.ai = OpenWebUIClient(state.settings, http, state.rate_limiters.get("openwebui"))
        state.vacancy_analyses = VacancyAnalyses()
        try:
            await recover_interrupted(state.session_factory)
        except Exception as exc:  # database (nog) niet bereikbaar: de backend start toch, /health meldt het
            logger.warning(
                "Onderbroken zoekopdrachten nakijken lukte niet",
                extra={"fields": {"event": "search.recover_failed", "errorType": type(exc).__name__}},
            )
        retention = asyncio.create_task(retention_loop(state.session_factory, state.error_log))
        try:
            yield
        finally:
            retention.cancel()
            with suppress(asyncio.CancelledError):
                await retention
            await state.search_runtime.jobs.stop()
            await state.vacancy_analyses.stop()
    # Bij afsluiten de databaseverbindingen netjes sluiten.
    await state.db_engine.dispose()


def create_app(
    settings: Settings | None = None,
    *,
    transport: httpx2.AsyncBaseTransport | None = None,
    rate_limiters: RateLimiters | None = None,
) -> FastAPI:
    """Maakt de app. `transport` en `rate_limiters` zijn alleen voor tests (nep-netwerk en nep-tijd)."""
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    for source_id in unknown_source_ids(settings):
        logger.warning(
            "Onbekende bron in ENABLED_SOURCES",
            extra={"fields": {"event": "config.unknown_source", "source": source_id}},
        )

    if settings.ai_enabled and not (settings.openwebui_url and settings.openwebui_model and settings.openwebui_api_key):
        logger.warning(
            "Het taalmodel staat aan, maar OPENWEBUI_URL, OPENWEBUI_API_KEY of OPENWEBUI_MODEL ontbreekt",
            extra={"fields": {"event": "config.ai_not_configured"}},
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
    # Foutenlog voor scherm 8. Ook de middleware schrijft erin (onverwachte fouten).
    app.state.error_log = ErrorLog(app.state.session_factory, settings.retention_log_days)
    # Of een zoekmethode nu werkt (GET /search-methods), 30 seconden onthouden.
    app.state.source_health = SourceHealth()
    # Eén limiet per externe dienst voor alle gebruikers samen (services/rate_limit.py).
    app.state.rate_limiters = rate_limiters or RateLimiters()
    app.state.http_transport = transport

    register_exception_handlers(app)
    # De laatst toegevoegde middleware draait als eerste: eerst het correlationId, dan de CSRF-controle en dan de
    # grens op de grootte (zodat ook een geweigerd verzoek een correlationId en een logregel krijgt).
    app.add_middleware(BodySizeLimitMiddleware)
    app.add_middleware(OriginCheckMiddleware, allowed_origins=settings.allowed_origins)
    app.add_middleware(RequestContextMiddleware)
    app.include_router(health.router)
    for router in v1.routers:
        app.include_router(router)
    return app
