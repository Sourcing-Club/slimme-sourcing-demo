"""Gestructureerde logging: één regel JSON per gebeurtenis, met correlationId.

Harde regel (AGENTS.md §3): geen persoonsgegevens in logs. Log daarom alleen vaste velden (gebeurtenis, status, duur,
aantallen, route) via `extra={"fields": {...}}`, en nooit namen, profiellinks, zoektekst of de inhoud van een verzoek.
Ook de tekst van een fout (exception) komt niet in de log, want die kan gegevens bevatten. Wel het soort fout en waar
hij ontstond.
"""

import json
import logging
import sys
import traceback
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

# Het correlationId van het verzoek dat nu loopt. De middleware zet het (core/middleware.py).
correlation_id_var: ContextVar[str | None] = ContextVar("correlation_id", default=None)

_HANDLER_NAME = "slimme-sourcing-json"
_record_factory_installed = False


class JsonFormatter(logging.Formatter):
    """Zet een logregel om naar één regel JSON."""

    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "correlationId": getattr(record, "correlation_id", None),
        }
        fields = getattr(record, "fields", None)
        if isinstance(fields, dict):
            entry.update(fields)
        if record.exc_info and record.exc_info[0] is not None:
            exc_type, _, tb = record.exc_info
            entry["errorType"] = exc_type.__name__
            # Alleen bestand, regel en functie: de tekst van de fout kan persoonsgegevens bevatten.
            entry["stack"] = [
                f"{'/'.join(Path(frame.filename).parts[-2:])}:{frame.lineno} in {frame.name}"
                for frame in traceback.extract_tb(tb)[-10:]
            ]
        return json.dumps(entry, ensure_ascii=False, default=str)


class _StdoutHandler(logging.StreamHandler):
    """Schrijft altijd naar de huidige sys.stdout (tests vervangen stdout per test)."""

    @property
    def stream(self) -> Any:
        return sys.stdout

    @stream.setter
    def stream(self, _value: Any) -> None:
        pass


def _install_record_factory() -> None:
    """Zet het correlationId op elke logregel op het moment dat die ontstaat."""
    global _record_factory_installed
    if _record_factory_installed:
        return
    base_factory = logging.getLogRecordFactory()

    def factory(*args: Any, **kwargs: Any) -> logging.LogRecord:
        record = base_factory(*args, **kwargs)
        record.correlation_id = correlation_id_var.get()
        return record

    logging.setLogRecordFactory(factory)
    _record_factory_installed = True


def configure_logging(level: str) -> None:
    """Alle logs (ook die van uvicorn) als JSON naar stdout. Mag vaker worden aangeroepen."""
    _install_record_factory()
    root = logging.getLogger()
    for handler in list(root.handlers):
        if handler.get_name() == _HANDLER_NAME:
            root.removeHandler(handler)
    handler = _StdoutHandler()
    handler.set_name(_HANDLER_NAME)
    handler.setFormatter(JsonFormatter())
    root.addHandler(handler)
    root.setLevel(level)

    # uvicorn logt via de root-logger. Zijn access-log staat uit, want die bevat de volledige URL met querystring.
    # De middleware logt elk verzoek zelf, met alleen de route.
    for name in ("uvicorn", "uvicorn.error"):
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers.clear()
        uvicorn_logger.propagate = True
    access_logger = logging.getLogger("uvicorn.access")
    access_logger.handlers.clear()
    access_logger.disabled = True

    # HTTP-clients loggen elke URL met querystring op INFO. Daar kunnen zoektermen of gebruikersnamen in staan.
    for name in ("httpx", "httpx2", "httpcore", "httpcore2"):
        logging.getLogger(name).setLevel(logging.WARNING)
    # pypdf meldt elke kleine fout in een pdf; de backend geeft zelf een nette melding als lezen niet lukt.
    logging.getLogger("pypdf").setLevel(logging.ERROR)
