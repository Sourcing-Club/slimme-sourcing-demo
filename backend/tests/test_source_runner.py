"""Eén bron uitvoeren: cache, foutmeldingen en logging zonder persoonsgegevens."""

import json
import logging

import httpx2
import pytest

from app.core.config import Settings
from app.core.logging import JsonFormatter
from app.schemas.vacancies import VacancyProfile
from app.services.rate_limit import RateLimiters
from app.services.source_runner import run_source
from app.sources.base import (
    Profile,
    SearchContext,
    Source,
    SourceError,
    SourceErrorKind,
    SourceOptions,
    SourceResult,
)
from tests.helpers import source_settings

pytestmark = pytest.mark.anyio

FICTIONAL_NAME = "Testpersoon Verzonnen"
FICTIONAL_QUERY = '"geheime zoektekst"'


class _Options(SourceOptions):
    term: str = "natuur"


class _FakeSource(Source):
    id = "nep"
    name = "Nepbron"
    description = "Alleen voor tests."
    options_model = _Options

    def __init__(self, result: SourceResult | None = None, error: SourceError | None = None) -> None:
        self.calls = 0
        self._result = result
        self._error = error

    def unavailable_reason(self, settings: Settings) -> str | None:
        return None

    def options_for_vacancy(self, vacancy: VacancyProfile, region: str) -> _Options:
        return _Options(term=vacancy.search_terms[0])

    async def search(self, options: _Options, context: SearchContext) -> SourceResult:
        self.calls += 1
        if self._error:
            raise self._error
        assert self._result is not None
        return self._result


class _FakeCache:
    def __init__(self, *, broken: bool = False) -> None:
        self.entries: dict[str, SourceResult] = {}
        self.broken = broken

    async def get(self, key: str) -> SourceResult | None:
        if self.broken:
            raise ConnectionError("database weg")
        result = self.entries.get(key)
        return result.model_copy(update={"from_cache": True}) if result else None

    async def put(self, key: str, source_id: str, result: SourceResult) -> None:
        if self.broken:
            raise ConnectionError("database weg")
        self.entries[key] = result


def _result(warnings: list[str] | None = None) -> SourceResult:
    profile = Profile(profile_url="https://nl.linkedin.com/in/fictief-testprofiel-1", name=FICTIONAL_NAME)
    return SourceResult(profiles=[profile], query=FICTIONAL_QUERY, provider="nep", warnings=warnings or [])


@pytest.fixture
async def context():
    async with httpx2.AsyncClient(transport=httpx2.MockTransport(lambda request: httpx2.Response(500))) as http:
        yield SearchContext(settings=source_settings(), http=http, limiters=RateLimiters())


def _source_logs(caplog: pytest.LogCaptureFixture) -> list[dict]:
    records = [r for r in caplog.records if getattr(r, "fields", {}).get("event") == "source.search"]
    return [json.loads(JsonFormatter().format(record)) for record in records]


async def test_second_identical_search_comes_from_the_cache(context: SearchContext) -> None:
    source, cache = _FakeSource(_result()), _FakeCache()

    first = await run_source(source, _Options(), context, cache)
    second = await run_source(source, _Options(term="  NATUUR "), context, cache)  # zelfde zoekopdracht

    assert source.calls == 1
    assert (first.from_cache, second.from_cache) == (False, True)
    assert second.profiles == first.profiles


async def test_incomplete_result_with_warnings_is_not_cached(context: SearchContext) -> None:
    source, cache = _FakeSource(_result(warnings=["Zoekmachine Bing werkte niet."])), _FakeCache()

    await run_source(source, _Options(), context, cache)
    await run_source(source, _Options(), context, cache)

    assert source.calls == 2
    assert cache.entries == {}


async def test_broken_cache_does_not_stop_the_search(context: SearchContext, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)

    result = await run_source(_FakeSource(_result()), _Options(), context, _FakeCache(broken=True))

    assert len(result.profiles) == 1
    assert "Cache niet bereikbaar" in caplog.messages


async def test_success_is_logged_without_personal_data(
    context: SearchContext, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)

    await run_source(_FakeSource(_result()), _Options(), context, None)

    [line] = _source_logs(caplog)
    assert (line["source"], line["status"], line["provider"], line["resultCount"], line["cacheHit"]) == (
        "nep",
        "done",
        "nep",
        1,
        False,
    )
    assert len(line["queryHash"]) == 12
    assert isinstance(line["durationMs"], float)
    assert FICTIONAL_NAME not in json.dumps(line)
    assert "geheime zoektekst" not in json.dumps(line)


async def test_source_error_is_logged_and_passed_on(context: SearchContext, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    error = SourceError(SourceErrorKind.QUOTA_EXHAUSTED, "Het tegoed bij Nepbron is op.")

    with pytest.raises(SourceError) as raised:
        await run_source(_FakeSource(error=error), _Options(), context, _FakeCache())

    assert raised.value is error
    [line] = _source_logs(caplog)
    assert (line["status"], line["errorKind"]) == ("failed", "quota_exhausted")
