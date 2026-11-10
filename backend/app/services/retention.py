"""Opruimen na de bewaartermijn (AOE §5.2, featurekaart backend-database-bewaartermijnen).

Elk uur: zoekopdrachten na RETENTION_SEARCH_DAYS (met hun kandidaten), kandidaten na RETENTION_CANDIDATE_DAYS,
verlopen cache en verlopen sessies. In de log alleen aantallen. Afgewezen kandidaten zijn al weg bij het besluit.
"""

import asyncio
import logging
from datetime import UTC, datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db import models

logger = logging.getLogger(__name__)

INTERVAL_SECONDS = 3600


async def cleanup(session_factory: async_sessionmaker[AsyncSession], now: datetime | None = None) -> dict[str, int]:
    """Verwijdert alles wat over de bewaartermijn is. Geeft per soort het aantal terug."""
    now = now or datetime.now(UTC)
    async with session_factory() as db:
        counts = {
            "searches": (await db.execute(delete(models.Search).where(models.Search.expires_at <= now))).rowcount,
            "candidates": (
                await db.execute(delete(models.Candidate).where(models.Candidate.expires_at <= now))
            ).rowcount,
            "cache": (
                await db.execute(delete(models.SourceCacheEntry).where(models.SourceCacheEntry.expires_at <= now))
            ).rowcount,
            "sessions": (
                await db.execute(delete(models.UserSession).where(models.UserSession.expires_at <= now))
            ).rowcount,
        }
        if counts["candidates"]:
            # Het aantal kandidaten in het overzicht (scherm 2) laten kloppen.
            remaining = (
                select(func.count())
                .where(models.Candidate.search_id == models.Search.id)
                .correlate(models.Search)
                .scalar_subquery()
            )
            await db.execute(update(models.Search).values(candidate_count=remaining))
        await db.commit()
    logger.info("Opgeruimd na de bewaartermijn", extra={"fields": {"event": "retention.cleanup", **counts}})
    return counts


async def retention_loop(session_factory: async_sessionmaker[AsyncSession]) -> None:
    """Draait zolang de backend draait. Een mislukte ronde (bijv. database weg) probeert hij het volgende uur weer."""
    while True:
        try:
            await cleanup(session_factory)
        except Exception as exc:
            logger.warning(
                "Opruimen lukte niet", extra={"fields": {"event": "retention.failed", "errorType": type(exc).__name__}}
            )
        await asyncio.sleep(INTERVAL_SECONDS)
