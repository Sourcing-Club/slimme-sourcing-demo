"""Cache van bronantwoorden in PostgreSQL, gedeeld tussen gebruikers.

Een herhaalde zoekopdracht (zelfde bron, zoekmachine en opties) kost zo geen tegoed en belast de zoekmachines niet
(zoals de '.gedaan.txt' van kandidaten_bulk.py). Let op: de cache bevat persoonsgegevens (openbare profielen).
Hij verloopt na CACHE_TTL_DAYS, en verlopen regels worden bij elke nieuwe opslag verwijderd.
"""

import hashlib
import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import SourceCacheEntry
from app.sources.base import SourceResult


def cache_key(source_id: str, scope: str, options: dict[str, Any]) -> str:
    """sha256 van bron, zoekmachine en opties. Hoofdletters en extra spaties maken geen verschil."""
    payload = {"source": source_id, "scope": scope, "options": _normalize(options)}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _normalize(value: Any) -> Any:
    if isinstance(value, str):
        return " ".join(value.split()).casefold()
    if isinstance(value, list):
        return [_normalize(item) for item in value]
    if isinstance(value, dict):
        return {key: _normalize(item) for key, item in value.items()}
    return value


class SourceCache:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        ttl: timedelta,
        *,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._session_factory = session_factory
        self._ttl = ttl
        self._clock = clock

    @property
    def enabled(self) -> bool:
        return self._ttl > timedelta(0)

    async def get(self, key: str) -> SourceResult | None:
        """Het opgeslagen antwoord, of None als er niets is of het verlopen is."""
        if not self.enabled:
            return None
        async with self._session_factory() as session:
            entry = await session.get(SourceCacheEntry, key)
        if entry is None or entry.expires_at <= self._clock():
            return None
        return SourceResult.model_validate(entry.payload).model_copy(update={"from_cache": True})

    async def put(self, key: str, source_id: str, result: SourceResult) -> None:
        """Slaat een antwoord op en ruimt meteen verlopen antwoorden op."""
        if not self.enabled:
            return
        now = self._clock()
        values = {
            "source_id": source_id,
            "created_at": now,
            "expires_at": now + self._ttl,
            "payload": result.model_copy(update={"from_cache": False}).model_dump(mode="json"),
        }
        async with self._session_factory() as session, session.begin():
            await session.execute(delete(SourceCacheEntry).where(SourceCacheEntry.expires_at <= now))
            await session.execute(
                insert(SourceCacheEntry)
                .values(key=key, **values)
                .on_conflict_do_update(index_elements=[SourceCacheEntry.key], set_=values)
            )
