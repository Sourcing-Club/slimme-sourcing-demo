"""Analyses van een vacature die nog lopen of net klaar zijn (POST en GET /api/v1/vacancies/analyses).

Het taalmodel doet op een laptop ruim een minuut over een vacature. Daarom is een analyse een lange taak
(AGENTS.md §5): de frontend krijgt meteen een id en vraagt daarna de status op.

Alles staat alleen in het geheugen van dit proces en verdwijnt na een kwartier: de backend bewaart een vacature
nergens. Na een herstart is een analyse dus weg; de frontend start hem dan opnieuw.
"""

import asyncio
import logging
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Literal

from app.ai.vacancy import AiOutcome
from app.schemas.vacancies import VacancyProfile

logger = logging.getLogger(__name__)

TTL_SECONDS = 15 * 60
# Het model doet er één tegelijk; meer dan twee wachtende analyses per gebruiker heeft geen zin.
MAX_RUNNING_PER_USER = 2
UNEXPECTED = "Er ging iets mis bij het taalmodel. Dit voorstel is gemaakt met vaste regels."


@dataclass
class Analysis:
    id: uuid.UUID
    user_id: uuid.UUID
    status: Literal["running", "done"]
    # Zolang het model bezig is: het voorstel van de vaste regels.
    profile: VacancyProfile
    ai_generated: bool = False
    model_version: str | None = None
    message: str | None = None
    expires_at: float = 0.0


class VacancyAnalyses:
    """Eén exemplaar per proces (app.state.vacancy_analyses)."""

    def __init__(self, *, ttl: float = TTL_SECONDS, clock: Callable[[], float] = time.monotonic) -> None:
        self._ttl = ttl
        self._clock = clock
        self._items: dict[uuid.UUID, Analysis] = {}
        self._tasks: set[asyncio.Task[None]] = set()

    def running_for(self, user_id: uuid.UUID) -> int:
        return sum(1 for item in self._items.values() if item.user_id == user_id and item.status == "running")

    def create(
        self,
        user_id: uuid.UUID,
        profile: VacancyProfile,
        refine: Callable[[], Awaitable[AiOutcome]] | None = None,
        *,
        message: str | None = None,
    ) -> Analysis:
        """Legt een analyse vast. Met `refine` loopt het taalmodel op de achtergrond; zonder is hij meteen klaar."""
        self._forget_expired()
        analysis = Analysis(
            id=uuid.uuid4(),
            user_id=user_id,
            status="running" if refine else "done",
            profile=profile,
            message=message,
            expires_at=self._clock() + self._ttl,
        )
        self._items[analysis.id] = analysis
        if refine is not None:
            # create_task neemt de context mee, dus ook het correlationId van het verzoek dat de analyse startte.
            task = asyncio.create_task(self._run(analysis, refine))
            self._tasks.add(task)
            task.add_done_callback(self._tasks.discard)
        return analysis

    async def _run(self, analysis: Analysis, refine: Callable[[], Awaitable[AiOutcome]]) -> None:
        try:
            outcome = await refine()
            analysis.profile = outcome.profile
            analysis.ai_generated = outcome.ai_generated
            analysis.model_version = outcome.model_version
            analysis.message = outcome.message
        except Exception:
            # Het voorstel van de regels blijft staan. Geen tekst van de fout in de log (core/logging.py).
            logger.exception("Analyse van een vacature mislukt", extra={"fields": {"event": "vacancy.analysis_failed"}})
            analysis.message = UNEXPECTED
        finally:
            analysis.status = "done"
            analysis.expires_at = self._clock() + self._ttl

    def get(self, analysis_id: uuid.UUID, user_id: uuid.UUID) -> Analysis | None:
        """De analyse van deze gebruiker. Van een ander, onbekend of verlopen: None."""
        self._forget_expired()
        analysis = self._items.get(analysis_id)
        return analysis if analysis is not None and analysis.user_id == user_id else None

    def _forget_expired(self) -> None:
        now = self._clock()
        for analysis_id in [
            key for key, item in self._items.items() if item.status == "done" and item.expires_at <= now
        ]:
            del self._items[analysis_id]

    async def wait(self) -> None:
        """Wacht tot alles klaar is (voor tests)."""
        while self._tasks:
            await asyncio.gather(*list(self._tasks), return_exceptions=True)

    async def stop(self) -> None:
        """Bij afsluiten: lopende analyses afbreken."""
        for task in list(self._tasks):
            task.cancel()
        await asyncio.gather(*list(self._tasks), return_exceptions=True)
