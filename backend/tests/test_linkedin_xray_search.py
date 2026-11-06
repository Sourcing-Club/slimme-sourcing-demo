"""LinkedIn X-ray: zoeken via SearXNG, Brave en Serper, met verzonnen voorbeeldantwoorden (geen echt netwerk)."""

import json

import httpx2
import pytest

from app.sources.base import SourceError, SourceErrorKind
from app.sources.linkedin_xray import LinkedInXrayOptions, LinkedInXraySource
from tests.helpers import FakeTime, fixture_json, search_context, source_settings

pytestmark = pytest.mark.anyio

SOURCE = LinkedInXraySource()
OPTIONS = LinkedInXrayOptions(keywords=["inspecteur natuur"])


def _searxng_pages(requests: list[httpx2.Request]):
    pages = {1: fixture_json("searxng_page1.json"), 2: fixture_json("searxng_page2.json")}

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        page = int(request.url.params["pageno"])
        return httpx2.Response(200, json=pages.get(page, pages[2]))  # vanaf pagina 3 niets nieuws

    return handler


async def _search(handler, settings=None, options=OPTIONS, time=None):
    async with search_context(handler, settings or source_settings(), time or FakeTime()) as context:
        return await SOURCE.search(options, context)


# ---------- SearXNG ----------


async def test_searxng_collects_profiles_over_pages_and_skips_other_pages() -> None:
    requests: list[httpx2.Request] = []
    time = FakeTime()

    result = await _search(_searxng_pages(requests), time=time)

    # Bedrijfspagina, vacature en bericht vallen af; het dubbele profiel (zonder subdomein) ook.
    assert [profile.profile_url for profile in result.profiles] == [
        "https://nl.linkedin.com/in/fictief-testprofiel-1",
        "https://nl.linkedin.com/in/fictief-testprofiel-2",
        "https://nl.linkedin.com/in/fictief-testprofiel-3",
    ]
    first, second, third = result.profiles
    assert (first.name, first.job_title, first.company, first.location) == (
        "Testpersoon Een",
        "Inspecteur natuur",
        "Provincie Voorbeeld",
        "Utrecht",
    )
    assert (second.name, second.job_title, second.location) == ("Voorbeeld Twee", "Groene boa", "Arnhem")
    assert (third.company, third.location) == ("Gemeente Voorbeeld", "Den Haag")
    assert result.provider == "searxng"
    assert result.query == '"inspecteur natuur" -intitle:"profiles" -inurl:"dir/" site:nl.linkedin.com/in'
    assert result.warnings == ["Zoekmachine Bing werkte niet (te veel verzoeken). Probeer het over een uur opnieuw."]
    assert set(result.links) == {"Google", "Bing"}
    # Pagina 3 gaf niets nieuws: dan stoppen.
    assert len(requests) == 3
    params = requests[0].url.params
    assert (params["format"], params["engines"], params["language"]) == ("json", "duckduckgo,bing", "nl-NL")
    # Rustig tempo: 3 seconden tussen de pagina's (gedeelde limiet).
    assert time.sleeps == [3.0, 3.0]


async def test_searxng_stops_as_soon_as_there_are_enough_profiles() -> None:
    requests: list[httpx2.Request] = []

    result = await _search(_searxng_pages(requests), options=LinkedInXrayOptions(keywords=["natuur"], max_results=2))

    assert len(result.profiles) == 2
    assert len(requests) == 1


async def test_searxng_not_reachable_gives_a_clear_message() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("verbinding geweigerd", request=request)

    with pytest.raises(SourceError) as error:
        await _search(handler)

    assert error.value.kind == SourceErrorKind.UNREACHABLE
    assert error.value.message == "Kan SearXNG niet bereiken. Draait de container?"


async def test_searxng_timeout_gives_a_clear_message() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ReadTimeout("te laat", request=request)

    with pytest.raises(SourceError) as error:
        await _search(handler)

    assert error.value.kind == SourceErrorKind.UNREACHABLE
    assert error.value.message == "SearXNG reageerde niet op tijd."


async def test_searxng_without_json_format_explains_the_setting() -> None:
    with pytest.raises(SourceError) as error:
        await _search(lambda request: httpx2.Response(403, text="Forbidden"))

    assert error.value.kind == SourceErrorKind.BAD_RESPONSE
    assert "search.formats" in error.value.message


async def test_unexpected_answer_gives_a_clear_message() -> None:
    with pytest.raises(SourceError) as error:
        await _search(lambda request: httpx2.Response(200, text="<html>geen json</html>"))

    assert error.value.kind == SourceErrorKind.BAD_RESPONSE
    assert error.value.message == "SearXNG gaf een onverwacht antwoord."


async def test_all_engines_blocked_closes_the_service_for_a_while() -> None:
    requests: list[httpx2.Request] = []
    blocked = {"results": [], "unresponsive_engines": [["duckduckgo", "CAPTCHA"], ["bing", "Suspended: access denied"]]}

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json=blocked)

    async with search_context(handler, source_settings(), FakeTime()) as context:
        with pytest.raises(SourceError) as first:
            await SOURCE.search(OPTIONS, context)
        # Daarna niet blijven aandringen: meteen een melding, zonder verzoek naar SearXNG.
        with pytest.raises(SourceError) as second:
            await SOURCE.search(OPTIONS, context)

    assert first.value.kind == SourceErrorKind.RATE_LIMITED
    assert first.value.message == (
        "DuckDuckGo en Bing gaven geen resultaten (mogelijk tijdelijk geblokkeerd). De bron staat 15 minuten uit."
    )
    assert second.value.kind == SourceErrorKind.RATE_LIMITED
    assert second.value.message == "SearXNG is tijdelijk dicht na een blokkade. Probeer het over 15 minuten opnieuw."
    assert len(requests) == 1


async def test_too_many_requests_waits_and_tries_again() -> None:
    answers = iter([httpx2.Response(429)])
    time = FakeTime()

    def handler(request: httpx2.Request) -> httpx2.Response:
        return next(answers, None) or httpx2.Response(200, json=fixture_json("searxng_page2.json"))

    result = await _search(handler, time=time)

    assert len(result.profiles) == 2
    assert time.sleeps[0] == 2.0  # eerste wachttijd uit het script


async def test_too_many_requests_that_keeps_coming_closes_the_service() -> None:
    requests: list[httpx2.Request] = []
    time = FakeTime()

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(429)

    async with search_context(handler, source_settings(source_cooldown_minutes=30), time) as context:
        with pytest.raises(SourceError) as error:
            await SOURCE.search(OPTIONS, context)
        blocked_for = context.limiters.get("searxng").blocked_for()

    assert error.value.kind == SourceErrorKind.RATE_LIMITED
    assert error.value.message == "SearXNG meldt te veel zoekopdrachten. De bron staat 30 minuten uit."
    assert len(requests) == 5  # eerste poging + 4 keer opnieuw (2, 4, 8, 16 s)
    assert [sleep for sleep in time.sleeps if sleep in (2.0, 4.0, 8.0, 16.0)] == [2.0, 4.0, 8.0, 16.0]
    assert blocked_for == 30 * 60


# ---------- Brave en Serper (standaard uit, #165) ----------


async def test_brave_sends_key_and_country_and_reads_results() -> None:
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json=fixture_json("brave_page1.json"))

    settings = source_settings(searxng_url=None, xray_providers=["brave"], brave_api_key="nep-sleutel-voor-tests")
    result = await _search(handler, settings, LinkedInXrayOptions(job_titles=["dierenarts"], country="uk"))

    assert [(p.name, p.job_title, p.location) for p in result.profiles] == [
        ("Testpersoon Vier", "Dierenarts", "London")
    ]
    assert result.provider == "brave"
    assert len(requests) == 1  # more_results_available = false
    request = requests[0]
    assert request.headers["X-Subscription-Token"] == "nep-sleutel-voor-tests"
    assert (request.url.params["country"], request.url.params["count"], request.url.params["offset"]) == (
        "GB",
        "20",
        "0",
    )


async def test_brave_refused_key_names_the_setting() -> None:
    settings = source_settings(searxng_url=None, xray_providers=["brave"], brave_api_key="nep-sleutel-voor-tests")

    with pytest.raises(SourceError) as error:
        await _search(lambda request: httpx2.Response(401), settings)

    assert error.value.kind == SourceErrorKind.AUTH_FAILED
    assert error.value.message == "Brave weigert de sleutel. Controleer BRAVE_API_KEY."


async def test_serper_posts_the_query_and_stops_at_an_empty_page() -> None:
    requests: list[httpx2.Request] = []
    pages = iter([fixture_json("serper_page1.json")])

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json=next(pages, {"organic": []}))

    settings = source_settings(searxng_url=None, xray_providers=["serper"], serper_api_key="nep-sleutel-voor-tests")
    result = await _search(handler, settings, LinkedInXrayOptions(job_titles=["handhaver natuur"]))

    assert [(p.name, p.location) for p in result.profiles] == [("Voorbeeld Vijf", "Zwolle")]
    assert len(requests) == 2
    body = json.loads(requests[0].content)
    assert body == {"q": result.query, "num": 10, "page": 1, "hl": "nl", "gl": "nl"}
    assert requests[0].headers["X-API-KEY"] == "nep-sleutel-voor-tests"


async def test_serper_without_credit_says_so() -> None:
    settings = source_settings(searxng_url=None, xray_providers=["serper"], serper_api_key="nep-sleutel-voor-tests")

    with pytest.raises(SourceError) as error:
        await _search(lambda request: httpx2.Response(402), settings)

    assert error.value.kind == SourceErrorKind.QUOTA_EXHAUSTED
    assert error.value.message == "Het tegoed bij Serper is op."


# ---------- welke zoekmachine ----------


async def test_auto_picks_the_first_configured_search_engine() -> None:
    requests: list[httpx2.Request] = []
    settings = source_settings(xray_providers=["brave", "searxng"])  # Brave staat aan, maar heeft geen sleutel

    result = await _search(_searxng_pages(requests), settings)

    assert result.provider == "searxng"


async def test_chosen_search_engine_that_is_not_configured_is_refused() -> None:
    with pytest.raises(SourceError) as error:
        await _search(
            lambda request: httpx2.Response(500), options=LinkedInXrayOptions(keywords=["x"], provider="serper")
        )

    assert error.value.kind == SourceErrorKind.NOT_CONFIGURED
    assert error.value.message == "Serper is niet ingesteld of staat uit. Vraag de beheerder."


async def test_without_any_search_engine_the_source_is_unavailable() -> None:
    settings = source_settings(searxng_url=None)

    assert SOURCE.unavailable_reason(settings) == (
        "Er is geen zoekmachine ingesteld (SEARXNG_URL ontbreekt). Vraag de beheerder."
    )
    with pytest.raises(SourceError) as error:
        await _search(lambda request: httpx2.Response(500), settings)
    assert error.value.kind == SourceErrorKind.NOT_CONFIGURED
