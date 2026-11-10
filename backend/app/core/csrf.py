"""CSRF-bescherming (featurekaart scherm 1).

De sessiecookie heeft SameSite=Lax: een andere website kan hem niet meesturen bij een POST. Daarnaast weigeren we
elke POST, PUT, PATCH en DELETE die zichtbaar van een andere herkomst komt (de header Origin of Sec-Fetch-Site).
Dat is nodig omdat 'alleen JSON-POSTs' niet overal kan: POST /searches stuurt een bestand mee.
"""

import logging

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.errors import problem_response

_UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
BLOCKED_TITLE = "Dit verzoek is geweigerd, omdat het niet van de app komt"

logger = logging.getLogger(__name__)


class OriginCheckMiddleware:
    def __init__(self, app: ASGIApp, allowed_origins: list[str]) -> None:
        self.app = app
        self.allowed_origins = {origin.lower().rstrip("/") for origin in allowed_origins}

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] in _UNSAFE_METHODS and not self._allowed(Headers(scope=scope)):
            logger.warning(
                "Verzoek van een andere herkomst geweigerd", extra={"fields": {"event": "http.csrf_blocked"}}
            )
            await problem_response(403, title=BLOCKED_TITLE)(scope, receive, send)
            return
        await self.app(scope, receive, send)

    def _allowed(self, headers: Headers) -> bool:
        origin = headers.get("origin")
        if origin is not None:
            return origin.lower().rstrip("/") in self.allowed_origins
        # Geen Origin (bijv. curl, een script of een test): alleen weigeren als de browser zegt dat het van een
        # andere site komt.
        return headers.get("sec-fetch-site", "same-origin") in ("same-origin", "none")
