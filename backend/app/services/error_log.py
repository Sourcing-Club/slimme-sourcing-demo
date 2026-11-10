"""Foutenlog voor de beheerder (scherm 8, GET /api/v1/admin/errors; docs/backend-contract.md endpoint 9).

Elke fout staat ook in de JSON-log; hier ziet de beheerder de laatste fouten zonder bij de logs te hoeven. Alleen een
korte Nederlandse melding die de backend zelf maakt (nooit de tekst van een exception), zonder persoonsgegevens, en
het correlationId: daarmee vindt de beheerder dezelfde fout terug in de JSON-log.
"""

import logging
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.logging import correlation_id_var
from app.db import models

logger = logging.getLogger(__name__)

MESSAGE_LENGTH = 500


class ErrorLog:
    """Eén exemplaar per proces (app.state.error_log)."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession], retention_days: int) -> None:
        self._session_factory = session_factory
        self._retention = timedelta(days=retention_days)

    def entry(self, event: str, message: str, *, source_id: str | None = None) -> models.ErrorLogEntry:
        """Een regel voor het foutenlog, om op te slaan in een transactie die toch al loopt."""
        now = datetime.now(UTC)
        return models.ErrorLogEntry(
            id=uuid.uuid4(),
            occurred_at=now,
            event=event,
            source_id=source_id,
            message=message[:MESSAGE_LENGTH],
            # Een zoekopdracht op de achtergrond heeft het correlationId van het verzoek dat hem startte.
            correlation_id=correlation_id_var.get() or str(uuid.uuid4()),
            expires_at=now + self._retention,
        )

    async def record(self, event: str, message: str, *, source_id: str | None = None) -> None:
        """Slaat een fout op. Lukt dat niet (bijv. de database is weg), dan alleen een waarschuwing in de JSON-log."""
        try:
            async with self._session_factory() as db:
                db.add(self.entry(event, message, source_id=source_id))
                await db.commit()
        except Exception as exc:
            logger.warning(
                "Fout opslaan in het foutenlog lukte niet",
                extra={"fields": {"event": "error_log.failed", "errorType": type(exc).__name__}},
            )
