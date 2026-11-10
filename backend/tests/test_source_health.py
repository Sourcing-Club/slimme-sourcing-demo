"""Werkt een zoekmethode nu? (`state` bij GET /search-methods). Zonder netwerk: een nep-SearXNG."""

import logging

import httpx2
import pytest

from app.services.source_health import CHECK_FAILED, SourceHealth
from app.sources.base import SearchContext, Source
from app.sources.exa import ExaSource
from app.sources.linkedin_xray import LinkedInXraySource
from tests.helpers import FakeTime, search_context, source_settings

pytestmark = pytest.mark.anyio

XRAY = LinkedInXraySource()
EXA = ExaSource()


class FakeSearxng:
    """Nep-SearXNG: /healthz geeft `status`, of de verbinding mislukt."""

    def __init__(self, status: int = 200, error: Exception | None = None) -> None:
        self.status = status
        self.error = error
        self.paths: list[str] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.paths.append(request.url.path)
        if self.error is not None:
            raise self.error
        return httpx2.Response(self.status, text="OK")


async def test_searxng_that_answers_is_up() -> None:
    searxng = FakeSearxng()
    async with search_context(searxng, source_settings(), FakeTime()) as context:
        assert await XRAY.down_reason(context) is None

    # Alleen /healthz: geen zoekopdracht bij DuckDuckGo of Bing.
    assert searxng.paths == ["/healthz"]


@pytest.mark.parametrize(
    ("searxng", "reason"),
    [
        (FakeSearxng(error=httpx2.ConnectError("geweigerd")), "Kan SearXNG niet bereiken. Draait de container?"),
        (FakeSearxng(error=httpx2.ReadTimeout("te laat")), "SearXNG reageerde niet op tijd."),
        (FakeSearxng(status=502), "SearXNG gaf een fout (HTTP 502)."),
    ],
)
async def test_searxng_that_does_not_answer_is_down(searxng: FakeSearxng, reason: str) -> None:
    async with search_context(searxng, source_settings(), FakeTime()) as context:
        assert await XRAY.down_reason(context) == reason


async def test_search_engine_that_is_closed_after_a_block_is_down_without_asking_it() -> None:
    searxng = FakeSearxng()
    async with search_context(searxng, source_settings(), FakeTime()) as context:
        context.limiters.get("searxng").block(600)
        reason = await XRAY.down_reason(context)

    assert reason == "SearXNG is tijdelijk dicht na een blokkade. Probeer het over 10 minuten opnieuw."
    assert searxng.paths == []


async def test_source_that_is_not_configured_is_down_with_the_reason() -> None:
    searxng = FakeSearxng()
    async with search_context(searxng, source_settings(searxng_url=None), FakeTime()) as context:
        assert await XRAY.down_reason(context) == XRAY.unavailable_reason(context.settings)
        assert await EXA.down_reason(context) == EXA.unavailable_reason(context.settings)

    assert searxng.paths == []


async def test_paid_services_are_never_asked() -> None:
    # Brave en Exa rekenen per verzoek: de status kost geen tegoed.
    network = FakeSearxng()
    settings = source_settings(xray_providers=["brave"], brave_api_key="nep-sleutel", exa_key="nep-sleutel")
    async with search_context(network, settings, FakeTime()) as context:
        assert await XRAY.down_reason(context) is None
        assert await EXA.down_reason(context) is None
        context.limiters.get("exa").block(60)
        assert (
            await EXA.down_reason(context)
            == "Exa is tijdelijk dicht na een blokkade. Probeer het over 1 minuut opnieuw."
        )

    assert network.paths == []


async def test_state_is_remembered_for_30_seconds_and_a_change_is_logged(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    searxng, time = FakeSearxng(), FakeTime()
    health = SourceHealth(clock=time.clock)
    async with search_context(searxng, source_settings(), time) as context:
        assert await health.down_reasons([XRAY], context) == [None]
        searxng.status = 500
        time.now += 29
        assert await health.down_reasons([XRAY], context) == [None]  # nog uit de cache
        time.now += 2
        assert await health.down_reasons([XRAY], context) == ["SearXNG gaf een fout (HTTP 500)."]

    assert searxng.paths == ["/healthz", "/healthz"]
    changes = [r for r in caplog.records if getattr(r, "fields", {}).get("event") == "source.state_changed"]
    assert [(r.fields["source"], r.fields["state"]) for r in changes] == [("linkedin-xray", "down")]


class _BrokenSource(LinkedInXraySource):
    async def down_reason(self, context: SearchContext) -> str | None:
        raise RuntimeError("stuk")


async def test_a_broken_check_makes_the_source_down_instead_of_failing_the_request() -> None:
    broken: Source = _BrokenSource()
    async with search_context(FakeSearxng(), source_settings(), FakeTime()) as context:
        assert await SourceHealth().down_reasons([broken], context) == [CHECK_FAILED]
