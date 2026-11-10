"""Verbinding met PostgreSQL (SQLAlchemy 2, async, psycopg 3)."""

import asyncio
import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import Settings

logger = logging.getLogger(__name__)

# Hoe lang /health op de database wacht. Kort houden: Docker vraagt /health vaak op.
HEALTH_TIMEOUT_SECONDS = 2.0


def build_engine(settings: Settings) -> AsyncEngine:
    """Maakt de engine. Er komt pas een verbinding bij het eerste gebruik."""
    return create_async_engine(
        settings.database_url_object(),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 3},
    )


def build_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Maakt sessies (één per taak). Na commit blijven objecten bruikbaar, zonder nieuwe query."""
    return async_sessionmaker(engine, expire_on_commit=False)


async def check_database(engine: AsyncEngine) -> bool:
    """True als de database antwoordt. Bij een fout logt hij alleen het soort fout, geen adres of melding."""
    try:
        async with asyncio.timeout(HEALTH_TIMEOUT_SECONDS), engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except Exception as exc:
        logger.warning(
            "Database niet bereikbaar",
            extra={"fields": {"event": "health.database_down", "errorType": type(exc).__name__}},
        )
        return False
    return True
