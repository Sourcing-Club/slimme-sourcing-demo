"""Werkt een zoekmethode nu? (`state` bij GET /search-methods, scherm 3 en 8; docs/backend-contract.md endpoint 6).

Met een korte cache (30 s): zo gaat niet elk verzoek alle bronnen af. Verandert de status, dan staat dat in de log.
"""

import asyncio
import logging
import time
from collections.abc import Callable

from app.sources.base import SearchContext, Source

logger = logging.getLogger(__name__)

TTL_SECONDS = 30.0
CHECK_FAILED = "De status van deze zoekmethode kon niet worden opgevraagd."


class SourceHealth:
    """Eén exemplaar per proces (app.state.source_health), gedeeld door alle gebruikers."""

    def __init__(self, ttl: float = TTL_SECONDS, *, clock: Callable[[], float] = time.monotonic) -> None:
        self._ttl = ttl
        self._clock = clock
        # Per bron: (geldig tot, reden of None). Een verlopen regel blijft staan om een verandering te zien.
        self._known: dict[str, tuple[float, str | None]] = {}

    async def down_reasons(self, sources: list[Source], context: SearchContext) -> list[str | None]:
        """Per bron None (werkt) of de reden waarom niet. Alle bronnen tegelijk."""
        return list(await asyncio.gather(*(self.down_reason(source, context) for source in sources)))

    async def down_reason(self, source: Source, context: SearchContext) -> str | None:
        known = self._known.get(source.id)
        if known is not None and known[0] > self._clock():
            return known[1]
        try:
            reason = await source.down_reason(context)
        except Exception as exc:
            logger.warning(
                "Status van een zoekmethode opvragen lukte niet",
                extra={
                    "fields": {"event": "source.state_failed", "source": source.id, "errorType": type(exc).__name__}
                },
            )
            reason = CHECK_FAILED
        self._known[source.id] = (self._clock() + self._ttl, reason)
        was_up = known is None or known[1] is None
        if was_up != (reason is None):
            logger.warning(
                "Status van een zoekmethode veranderd",
                extra={"fields": {"event": "source.state_changed", "source": source.id, "state": _state(reason)}},
            )
        return reason


def _state(reason: str | None) -> str:
    return "up" if reason is None else "down"
