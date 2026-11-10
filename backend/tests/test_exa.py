"""Exa: zoeken in gewone taal, met een verzonnen antwoord in de vorm van docs.exa.ai (geen echt netwerk)."""

import json
import logging

import httpx2
import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.sources.base import SourceError, SourceErrorKind
from app.sources.exa import ExaOptions, ExaSource, to_profile
from tests.helpers import FakeTime, fixture_json, search_context, source_settings

SOURCE = ExaSource()
OPTIONS = ExaOptions(query="inspecteur natuur die werkt bij een provincie")


def _settings(**overrides) -> Settings:
    return source_settings(exa_key="nep-sleutel-voor-tests", **overrides)


async def _search(handler, options=OPTIONS, settings=None, time=None):
    async with search_context(handler, settings or _settings(), time or FakeTime()) as context:
        return await SOURCE.search(options, context)


def _ok(requests: list[httpx2.Request]):
    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json=fixture_json("exa_search.json"))

    return handler


# ---------- verzoek en resultaten ----------


@pytest.mark.anyio
async def test_request_follows_the_script_and_the_exa_docs() -> None:
    requests: list[httpx2.Request] = []

    await _search(_ok(requests))

    [request] = requests
    assert (request.method, str(request.url)) == ("POST", "https://api.exa.ai/search")
    assert request.headers["x-api-key"] == "nep-sleutel-voor-tests"
    assert json.loads(request.content) == {
        "query": "inspecteur natuur die werkt bij een provincie",
        "type": "auto",
        "category": "people",
        "numResults": 25,
        "contents": {"highlights": {"maxCharacters": 600}},
        "userLocation": "NL",
    }
    # Diep zoeken kan lang duren: niet afbreken na de standaard 30 seconden.
    assert request.extensions["timeout"]["read"] == 120.0


@pytest.mark.anyio
async def test_options_change_the_request() -> None:
    requests: list[httpx2.Request] = []
    options = ExaOptions(query="dierenarts", country="all", search_type="deep", linkedin_only=True, max_results=100)

    await _search(_ok(requests), options)

    body = json.loads(requests[0].content)
    assert "userLocation" not in body
    assert (body["type"], body["numResults"], body["includeDomains"]) == ("deep", 100, ["linkedin.com"])


@pytest.mark.anyio
async def test_results_become_profiles_with_work_and_education() -> None:
    result = await _search(_ok([]))

    # Het dubbele profiel (www. en ?trk=) valt af; de persoonlijke site blijft.
    assert [profile.profile_url for profile in result.profiles] == [
        "https://nl.linkedin.com/in/fictief-testprofiel-6",
        "https://nl.linkedin.com/in/fictief-testprofiel-7",
        "https://fictief-voorbeeld.example/over-mij",
    ]
    six, seven, eight = result.profiles
    # Huidige baan = zonder einddatum, ook als die niet de eerste in de lijst is.
    assert (six.name, six.job_title, six.company, six.location) == (
        "Testpersoon Zes",
        "Inspecteur natuur",
        "Provincie Voorbeeld",
        "Utrecht, Nederland",
    )
    assert six.details == {
        "Sinds": "2019-03 - heden",
        "Opleiding": "Bachelor Bos- en natuurbeheer, Fictieve Hogeschool",
        "Eerdere functies": "Boswachter bij Fictief Natuurbeheer",
    }
    assert six.snippet == "Inspecteur natuur bij een verzonnen provincie. Groene boa met ervaring in toezicht."
    # Zonder gegevens van Exa: naam, functie en bedrijf uit de titel.
    assert (seven.name, seven.job_title, seven.company, seven.details) == ("Voorbeeld Zeven", "Handhaver", "NVWA", {})
    assert (eight.name, eight.location) == ("Fictief Acht", "Gent, België")
    assert (result.provider, result.query, result.cost_usd, result.skipped) == (
        "exa",
        "inspecteur natuur die werkt bij een provincie",
        0.0125,
        0,
    )
    assert result.warnings == []


@pytest.mark.anyio
async def test_not_at_skips_people_who_work_there_now() -> None:
    options = ExaOptions(query="handhaver natuur", not_at=["nvwa", "Voedsel- en Warenautoriteit"])

    result = await _search(_ok([]), options)

    assert "https://nl.linkedin.com/in/fictief-testprofiel-7" not in [p.profile_url for p in result.profiles]
    assert result.skipped == 1


@pytest.mark.anyio
async def test_exa_warnings_are_logged_without_their_text(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)

    await _search(_ok([]))

    [record] = [r for r in caplog.records if getattr(r, "fields", {}).get("event") == "source.exa_warning"]
    assert record.fields == {"event": "source.exa_warning", "code": "NUM_RESULTS_ADJUSTED", "path": "numResults"}
    assert "Verzonnen melding" not in caplog.text


def test_profile_from_result_without_anything_useful_stays_empty() -> None:
    profile = to_profile({"url": "https://nl.linkedin.com/in/fictief-testprofiel-9", "entities": [None, {}]})

    assert (profile.name, profile.job_title, profile.company, profile.details) == ("", "", "", {})


# ---------- fouten (zoals gedocumenteerd door Exa) ----------


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("status", "kind", "message"),
    [
        (401, SourceErrorKind.AUTH_FAILED, "Exa weigert de sleutel. Controleer EXA_KEY."),
        (
            402,
            SourceErrorKind.QUOTA_EXHAUSTED,
            "Het Exa-tegoed is op of het budget is bereikt. Kijk op dashboard.exa.ai.",
        ),
        (
            403,
            SourceErrorKind.AUTH_FAILED,
            "Exa staat dit niet toe voor dit account (functie uit of team geblokkeerd).",
        ),
        (400, SourceErrorKind.BAD_RESPONSE, "Exa accepteert deze zoekinstellingen niet."),
        (500, SourceErrorKind.BAD_RESPONSE, "Exa gaf een fout (HTTP 500)."),
    ],
)
async def test_errors_get_a_clear_dutch_message(status: int, kind: SourceErrorKind, message: str) -> None:
    with pytest.raises(SourceError) as error:
        await _search(lambda request: httpx2.Response(status, json={"requestId": "x", "error": "nep", "tag": "nep"}))

    assert (error.value.kind, error.value.message) == (kind, message)


@pytest.mark.anyio
async def test_temporarily_unavailable_is_tried_again() -> None:
    answers = iter([httpx2.Response(503)])
    time = FakeTime()

    result = await _search(
        lambda request: next(answers, None) or httpx2.Response(200, json=fixture_json("exa_search.json")), time=time
    )

    assert len(result.profiles) == 3
    assert 2.0 in time.sleeps


@pytest.mark.anyio
async def test_unavailable_after_retries_says_so() -> None:
    with pytest.raises(SourceError) as error:
        await _search(lambda request: httpx2.Response(503))

    assert (error.value.kind, error.value.message) == (
        SourceErrorKind.UNREACHABLE,
        "Exa is tijdelijk niet beschikbaar. Probeer het later opnieuw.",
    )


@pytest.mark.anyio
async def test_not_reachable_says_so() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("geen netwerk", request=request)

    with pytest.raises(SourceError) as error:
        await _search(handler)

    assert (error.value.kind, error.value.message) == (SourceErrorKind.UNREACHABLE, "Kan Exa niet bereiken.")


@pytest.mark.anyio
async def test_without_key_exa_is_unavailable_and_sends_nothing() -> None:
    requests: list[httpx2.Request] = []
    settings = source_settings(exa_key=None)

    assert SOURCE.unavailable_reason(settings) == (
        "Er is geen sleutel voor Exa ingesteld (EXA_KEY ontbreekt). Vraag de beheerder."
    )
    with pytest.raises(SourceError) as error:
        await _search(_ok(requests), settings=settings)
    assert error.value.kind == SourceErrorKind.NOT_CONFIGURED
    assert requests == []


# ---------- opties ----------


@pytest.mark.parametrize(
    "values",
    [
        {},
        {"query": "ab"},
        {"query": "dierenarts", "maxResults": 101},
        {"query": "dierenarts", "country": "XX"},
        {"query": "dierenarts", "searchType": "neural"},
    ],
)
def test_invalid_options_are_refused(values: dict) -> None:
    with pytest.raises(ValidationError):
        ExaOptions.model_validate(values)


def test_options_have_the_script_defaults() -> None:
    options = ExaOptions.model_validate({"query": "dierenarts"})

    assert (options.max_results, options.country, options.search_type, options.linkedin_only, options.not_at) == (
        25,
        "NL",
        "auto",
        False,
        [],
    )
