"""Middleware per verzoek: correlationId, verzoek loggen (zonder persoonsgegevens), onverwachte fouten afvangen en in
het foutenlog zetten."""

import logging
import re
import time
import uuid

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import problem_response
from app.core.logging import correlation_id_var

CORRELATION_HEADER = "X-Correlation-ID"
# Een meegestuurd id nemen we alleen over als het er veilig uitziet (geen log-injectie, niet te lang).
_VALID_CORRELATION_ID = re.compile(r"[A-Za-z0-9._-]{8,64}")
# Docker vraagt /health elke 15 seconden op; die verzoeken loggen we alleen op DEBUG.
_QUIET_ROUTES = frozenset({"/health"})

logger = logging.getLogger("app.request")


class RequestContextMiddleware:
    """Geeft elk verzoek een correlationId (ook in het antwoord) en logt status en duur per route."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        correlation_id = _incoming_correlation_id(scope) or str(uuid.uuid4())
        token = correlation_id_var.set(correlation_id)
        started = time.perf_counter()
        status_code = 500
        response_started = False

        async def send_with_correlation_id(message: Message) -> None:
            nonlocal status_code, response_started
            if message["type"] == "http.response.start":
                response_started = True
                status_code = message["status"]
                MutableHeaders(scope=message)[CORRELATION_HEADER] = correlation_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_correlation_id)
        except Exception as exc:
            # Geen tekst van de fout in de log of het antwoord: alleen het soort fout (zie core/logging.py).
            logger.exception(
                "Onverwachte fout", extra={"fields": {"event": "http.unhandled_error", "route": _route(scope)}}
            )
            # Was het antwoord al begonnen, dan kan er geen nette 500 meer achteraan: de server breekt het af.
            already_started = response_started
            if not already_started:
                await problem_response(500)(scope, receive, send_with_correlation_id)
            # Pas na het antwoord: de gebruiker wacht niet op het foutenlog.
            await _record_error(scope, exc)
            if already_started:
                raise
        finally:
            route = _route(scope)
            logger.log(
                logging.DEBUG if route in _QUIET_ROUTES else logging.INFO,
                "Verzoek afgehandeld",
                extra={
                    "fields": {
                        "event": "http.request",
                        "method": scope["method"],
                        "route": route,
                        "status": status_code,
                        "durationMs": round((time.perf_counter() - started) * 1000, 1),
                    }
                },
            )
            correlation_id_var.reset(token)


def _incoming_correlation_id(scope: Scope) -> str | None:
    for name, value in scope["headers"]:
        if name == b"x-correlation-id":
            candidate = value.decode("latin-1")
            return candidate if _VALID_CORRELATION_ID.fullmatch(candidate) else None
    return None


def _route(scope: Scope) -> str | None:
    """De route zonder ingevulde waarden, bijv. '/api/v1/searches/{search_id}'. Nooit de echte URL of querystring."""
    return getattr(scope.get("route"), "path", None)


async def _record_error(scope: Scope, exc: Exception) -> None:
    """Zet de fout in het foutenlog van scherm 8 (app.state.error_log, services/error_log.py): route en soort fout,
    nooit de tekst van de fout."""
    error_log = getattr(getattr(scope.get("app"), "state", None), "error_log", None)
    if error_log is not None:
        route = _route(scope) or "onbekende route"
        await error_log.record(
            "http.unhandled_error", f"Onverwachte fout bij {scope['method']} {route} ({type(exc).__name__})."
        )
