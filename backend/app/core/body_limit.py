"""Grens op de grootte van een verzoek. Zonder grens haalt de backend een groot bestand helemaal binnen voordat hij
het weigert (review van #241: `vacancyFile` wordt nog niet gelezen, maar wel geüpload)."""

from fastapi import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import problem_response

# Een vacaturebestand mag max. 5 MB zijn (docs/backend-contract.md, endpoint 5). Met de rest van het formulier is
# 6 MB ruim genoeg; alle andere verzoeken zijn veel kleiner.
MAX_REQUEST_BYTES = 6 * 1024 * 1024


class BodySizeLimitMiddleware:
    """Een verzoek boven `max_bytes` krijgt 413: meteen als de Content-Length te groot is, anders zodra er te veel
    binnenkomt (een upload zonder Content-Length)."""

    def __init__(self, app: ASGIApp, max_bytes: int = MAX_REQUEST_BYTES) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        length = _content_length(scope)
        if length is not None and length > self.max_bytes:
            await problem_response(413)(scope, receive, send)
            return

        received = 0

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    # FastAPI geeft een HTTPException tijdens het lezen van het formulier door; core/errors.py maakt
                    # er een problem+json van, met dezelfde titel als hierboven.
                    raise HTTPException(status_code=413)
            return message

        await self.app(scope, limited_receive, send)


def _content_length(scope: Scope) -> int | None:
    for name, value in scope["headers"]:
        if name == b"content-length":
            try:
                return int(value)
            except ValueError:
                return None
    return None
