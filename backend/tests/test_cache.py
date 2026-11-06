"""Cache van bronantwoorden in PostgreSQL."""

import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import BACKEND_DIR, DB_DRIVER
from app.db.models import SourceCacheEntry
from app.services.cache import SourceCache, cache_key
from app.sources.base import Profile, SourceResult

# ---------- sleutel (zonder database) ----------


def test_cache_key_ignores_case_and_extra_spaces() -> None:
    assert cache_key("linkedin-xray", "searxng", {"keywords": ["Inspecteur  Natuur"]}) == cache_key(
        "linkedin-xray", "searxng", {"keywords": [" inspecteur natuur"]}
    )


def test_cache_key_differs_per_search_engine_and_option() -> None:
    base = cache_key("linkedin-xray", "searxng", {"keywords": ["natuur"]})

    assert base != cache_key("linkedin-xray", "brave", {"keywords": ["natuur"]})
    assert base != cache_key("linkedin-xray", "searxng", {"keywords": ["natuur"], "country": "be"})
    assert len(base) == 64


# ---------- opslag (echte PostgreSQL) ----------


class _Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 11, 6, 12, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
async def session_factory(database_url: str) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    url = make_url(database_url).set(drivername=DB_DRIVER)
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.attributes["database_url"] = url
    config.attributes["configure_logger"] = False
    # Alembic draait zijn eigen event loop; daarom in een aparte thread.
    await asyncio.to_thread(command.upgrade, config, "head")
    engine = create_async_engine(url)
    async with engine.begin() as connection:
        await connection.execute(text("DELETE FROM source_cache"))
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


def _result() -> SourceResult:
    profile = Profile(profile_url="https://nl.linkedin.com/in/fictief-testprofiel-1", name="Testpersoon Een")
    return SourceResult(profiles=[profile], query='"natuur"', provider="searxng")


async def _rows(session_factory: async_sessionmaker[AsyncSession]) -> int:
    async with session_factory() as session:
        return await session.scalar(select(func.count()).select_from(SourceCacheEntry)) or 0


@pytest.mark.db
@pytest.mark.anyio
async def test_stored_result_comes_back_until_it_expires(session_factory) -> None:
    clock = _Clock()
    cache = SourceCache(session_factory, timedelta(days=7), clock=clock)

    await cache.put("a" * 64, "linkedin-xray", _result())
    found = await cache.get("a" * 64)

    assert found is not None
    assert found.from_cache is True
    assert found.profiles[0].name == "Testpersoon Een"
    clock.now += timedelta(days=7)
    assert await cache.get("a" * 64) is None


@pytest.mark.db
@pytest.mark.anyio
async def test_storing_removes_expired_rows_and_replaces_the_same_key(session_factory) -> None:
    clock = _Clock()
    cache = SourceCache(session_factory, timedelta(days=1), clock=clock)
    await cache.put("a" * 64, "linkedin-xray", _result())
    await cache.put("b" * 64, "linkedin-xray", _result())

    clock.now += timedelta(days=2)
    await cache.put("b" * 64, "linkedin-xray", _result())

    assert await _rows(session_factory) == 1  # 'a' was verlopen en is weg; 'b' is vervangen
    assert await cache.get("b" * 64) is not None


@pytest.mark.db
@pytest.mark.anyio
async def test_cache_with_ttl_zero_stores_nothing(session_factory) -> None:
    cache = SourceCache(session_factory, timedelta(0))

    await cache.put("a" * 64, "linkedin-xray", _result())

    assert await cache.get("a" * 64) is None
    assert await _rows(session_factory) == 0
