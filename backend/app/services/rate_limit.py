"""Gedeelde limiet per externe dienst, voor alle gebruikers samen.

Zo houden we het rustige tempo van de scripts aan en worden we niet geblokkeerd; vooral DuckDuckGo en Bing (via
SearXNG) zijn gevoelig. De limiet leeft in het geheugen van het backendproces. Daarom draait de backend als één
proces (zie Dockerfile); bij meer processen moet de limiet naar de database.
"""

import asyncio
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass


@dataclass(frozen=True)
class RateLimit:
    # Minimale tijd in seconden tussen het begin van twee verzoeken.
    min_interval: float
    # Hoeveel verzoeken tegelijk mogen lopen.
    max_concurrency: int = 1


# Het tempo uit de scripts (linkedin_zoeken.py). Een dienst die hier niet staat, krijgt DEFAULT_LIMIT.
SERVICE_LIMITS: dict[str, RateLimit] = {
    "searxng": RateLimit(min_interval=3.0),
    "brave": RateLimit(min_interval=1.1),  # gratis abonnement: 1 verzoek per seconde
    "serper": RateLimit(min_interval=0.5),
    # Exa staat 10 verzoeken per seconde toe op /search (docs.exa.ai); wij blijven daar ruim onder.
    "exa": RateLimit(min_interval=0.2, max_concurrency=2),
    # ORCID (openbare API met eigen client): 12 verzoeken per seconde, piek 40 (info.orcid.org, API limits).
    # Wij doen er ±10 per seconde, max. 4 tegelijk: 1000 profielen in ruim anderhalve minuut.
    "orcid": RateLimit(min_interval=0.1, max_concurrency=4),
    # Het lokale taalmodel: één aanroep tegelijk. Zonder videokaart wordt meer tegelijk alleen maar trager.
    "ollama": RateLimit(min_interval=0.0),
    # Kev (beoordelen): twee kandidaten tegelijk. Kev zet de vragen van één kandidaat zelf in batches.
    "kev": RateLimit(min_interval=0.0, max_concurrency=2),
}
DEFAULT_LIMIT = RateLimit(min_interval=1.0)


class ServiceLimiter:
    """Limiet voor één dienst: pauze tussen verzoeken, max. gelijktijdig, en tijdelijk dicht na een blokkade."""

    def __init__(
        self,
        service: str,
        limit: RateLimit,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self.service = service
        self.limit = limit
        # Ook gebruikt om te wachten bij 'te veel verzoeken' (services/http.py); tests geven een nep-sleep mee.
        self.sleep = sleep
        self._clock = clock
        self._semaphore = asyncio.Semaphore(limit.max_concurrency)
        self._lock = asyncio.Lock()
        self._next_start = 0.0
        self._blocked_until = 0.0

    @asynccontextmanager
    async def slot(self) -> AsyncIterator[None]:
        """Wacht tot er weer een verzoek naar deze dienst mag, en houdt zolang een plek bezet."""
        async with self._semaphore:
            async with self._lock:
                wait = self._next_start - self._clock()
                if wait > 0:
                    await self.sleep(wait)
                self._next_start = self._clock() + self.limit.min_interval
            yield

    def block(self, seconds: float) -> None:
        """Zet de dienst tijdelijk dicht, zodat we na een blokkade niet blijven aandringen."""
        self._blocked_until = max(self._blocked_until, self._clock() + seconds)

    def blocked_for(self) -> float:
        """Hoeveel seconden de dienst nog dicht is (0 = open)."""
        return max(0.0, self._blocked_until - self._clock())


class RateLimiters:
    """Alle limieten van het proces. Eén exemplaar, gedeeld door alle verzoeken en gebruikers."""

    def __init__(
        self,
        limits: dict[str, RateLimit] | None = None,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._limits = SERVICE_LIMITS if limits is None else limits
        self._clock = clock
        self._sleep = sleep
        self._limiters: dict[str, ServiceLimiter] = {}

    def get(self, service: str) -> ServiceLimiter:
        if service not in self._limiters:
            limit = self._limits.get(service, DEFAULT_LIMIT)
            self._limiters[service] = ServiceLimiter(service, limit, clock=self._clock, sleep=self._sleep)
        return self._limiters[service]
