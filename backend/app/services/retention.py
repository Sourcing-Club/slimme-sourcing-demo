"""Opruimen na de bewaartermijn (AOE §5.2, featurekaart backend-database-bewaartermijnen).

Elk uur: zoekopdrachten na RETENTION_SEARCH_DAYS (met hun kandidaten), kandidaten na RETENTION_CANDIDATE_DAYS,
verlopen cache en verlopen sessies, en het fouten- en exportlog na RETENTION_LOG_DAYS. In de log alleen aantallen.
Afgewezen kandidaten zijn al weg bij het besluit. Daarna: zoekopdrachten die blijven hangen op 'failed' zetten.
"""

import asyncio
import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.logging import correlation_id_var
from app.db import models
from app.services.error_log import ErrorLog
from app.services.searches import fail_stalled

logger = logging.getLogger(__name__)

INTERVAL_SECONDS = 3600

# Alles met een vervaldatum (expires_at). Zoekopdrachten eerst: hun kandidaten gaan mee (ON DELETE CASCADE).
_EXPIRING = (
    ("searches", models.Search),
    ("candidates", models.Candidate),
    ("cache", models.SourceCacheEntry),
    ("sessions", models.UserSession),
    ("errors", models.ErrorLogEntry),
    ("exports", models.ExportLogEntry),
)


async def cleanup(session_factory: async_sessionmaker[AsyncSession], now: datetime | None = None) -> dict[str, int]:
    """Verwijdert alles wat over de bewaartermijn is. Geeft per soort het aantal terug."""
    now = now or datetime.now(UTC)
    async with session_factory() as db:
        counts: dict[str, int] = {}
        for name, model in _EXPIRING:
            counts[name] = (await db.execute(delete(model).where(model.expires_at <= now))).rowcount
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


async def retention_loop(session_factory: async_sessionmaker[AsyncSession], error_log: ErrorLog) -> None:
    """Draait zolang de backend draait. Een mislukte ronde (bijv. database weg) probeert hij het volgende uur weer."""
    while True:
        # Elke ronde een eigen correlationId: zo hoort een fout op scherm 8 bij de logregels van die ronde.
        correlation_id_var.set(str(uuid.uuid4()))
        try:
            await cleanup(session_factory)
            await fail_stalled(session_factory)
        except Exception as exc:
            logger.warning(
                "Opruimen lukte niet", extra={"fields": {"event": "retention.failed", "errorType": type(exc).__name__}}
            )
            await error_log.record(
                "retention.failed", f"Opruimen na de bewaartermijn lukte niet ({type(exc).__name__})."
            )
        await asyncio.sleep(INTERVAL_SECONDS)
