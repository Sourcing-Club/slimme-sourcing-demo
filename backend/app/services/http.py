"""HTTP naar externe diensten: één client met time-outs, binnen de gedeelde limiet, en wachten bij 429."""

import httpx2

from app import __version__
from app.services.rate_limit import ServiceLimiter

USER_AGENT = f"slimme-sourcing-backend/{__version__} (NVWA PoC)"
# Opnieuw proberen bij 'te veel verzoeken' (429) en 'tijdelijk niet beschikbaar' (503; zo adviseert Exa het ook).
RETRY_STATUSES = frozenset({429, 503})
# Wachttijden zonder Retry-After, zoals in linkedin_zoeken.py: 2, 4, 8 en 16 seconden.
BACKOFF_SECONDS = (2.0, 4.0, 8.0, 16.0)
# Langer dan dit wachten we niet op een Retry-After; dan geldt de dienst als geblokkeerd.
MAX_RETRY_AFTER_SECONDS = 60.0


def build_http_client(transport: httpx2.AsyncBaseTransport | None = None) -> httpx2.AsyncClient:
    """De client voor alle bronnen. Geen redirects volgen: een bron hoort direct te antwoorden.

    `transport` is alleen voor tests (een nep-netwerk met verzonnen antwoorden).
    """
    return httpx2.AsyncClient(
        timeout=httpx2.Timeout(30.0, connect=5.0),
        headers={"User-Agent": USER_AGENT},
        follow_redirects=False,
        transport=transport,
    )


async def send_with_retry(
    client: httpx2.AsyncClient, limiter: ServiceLimiter, request: httpx2.Request
) -> httpx2.Response:
    """Stuurt een verzoek binnen de limiet van de dienst. Bij 429 of 503 wacht hij en probeert het opnieuw
    (max. 4 keer).

    Na de laatste poging komt het antwoord gewoon terug; de bron maakt er een nette melding van.
    Een netwerkfout (httpx2.TransportError) gaat door naar de bron.
    """
    for attempt in range(len(BACKOFF_SECONDS) + 1):
        async with limiter.slot():
            response = await client.send(request)
        if response.status_code not in RETRY_STATUSES or attempt == len(BACKOFF_SECONDS):
            return response
        await response.aclose()
        await limiter.sleep(_retry_after(response) or BACKOFF_SECONDS[attempt])
    raise AssertionError("niet bereikbaar")  # pragma: no cover


def _retry_after(response: httpx2.Response) -> float | None:
    """Retry-After in seconden, als de dienst die meegeeft (en niet absurd lang)."""
    value = response.headers.get("Retry-After", "")
    if not value.isdigit():
        return None
    return min(float(value), MAX_RETRY_AFTER_SECONDS)
