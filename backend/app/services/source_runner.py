"""Eén bron uitvoeren: eerst de cache, dan de bron zelf, en loggen zonder persoonsgegevens.

De zoekopdracht-API (stap 5) roept dit per bron aan, voor alle bronnen tegelijk.
"""

import logging
import time
from typing import Any

from app.services.cache import SourceCache, cache_key
from app.sources.base import SearchContext, Source, SourceError, SourceResult

logger = logging.getLogger(__name__)


async def run_source(source: Source, options: Any, context: SearchContext, cache: SourceCache | None) -> SourceResult:
    """Antwoord van één bron. Gooit `SourceError` (met een Nederlandse melding) als de bron het niet kan."""
    started = time.perf_counter()
    # Alleen vaste velden in de log: geen zoektekst, namen of links. De hash koppelt logregels aan de cache.
    fields: dict[str, Any] = {"event": "source.search", "source": source.id}
    try:
        key = cache_key(source.id, source.cache_scope(options, context.settings), options.model_dump(mode="json"))
        fields["queryHash"] = key[:12]
        result = await _cache_get(cache, key, fields)
        if result is None:
            result = await source.search(options, context)
            # Een antwoord met waarschuwingen (bijv. één zoekmachine viel uit) is onvolledig: niet bewaren.
            if not result.warnings:
                await _cache_put(cache, key, source.id, result, fields)
    except SourceError as exc:
        logger.warning(
            "Bron gaf een fout",
            extra={"fields": {**fields, "status": "failed", "errorKind": exc.kind.value, "durationMs": _ms(started)}},
        )
        raise

    logger.info(
        "Bron doorzocht",
        extra={
            "fields": {
                **fields,
                "status": "done",
                "provider": result.provider,
                "resultCount": len(result.profiles),
                "skippedCount": result.skipped,
                "warningCount": len(result.warnings),
                "cacheHit": result.from_cache,
                "costUsd": result.cost_usd,
                "durationMs": _ms(started),
            }
        },
    )
    return result


async def _cache_get(cache: SourceCache | None, key: str, fields: dict[str, Any]) -> SourceResult | None:
    # Werkt de cache niet (bijv. database weg), dan zoeken we gewoon zonder.
    if cache is None:
        return None
    try:
        return await cache.get(key)
    except Exception as exc:
        logger.warning("Cache niet bereikbaar", extra={"fields": {**fields, "errorType": type(exc).__name__}})
        return None


async def _cache_put(
    cache: SourceCache | None, key: str, source_id: str, result: SourceResult, fields: dict[str, Any]
) -> None:
    if cache is None:
        return
    try:
        await cache.put(key, source_id, result)
    except Exception as exc:
        logger.warning("Cache niet bereikbaar", extra={"fields": {**fields, "errorType": type(exc).__name__}})


def _ms(started: float) -> float:
    return round((time.perf_counter() - started) * 1000, 1)
