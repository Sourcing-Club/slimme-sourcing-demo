"""ORCID: zoeken en per profiel het record ophalen, met verzonnen antwoorden (geen echt netwerk)."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.schemas.vacancies import VacancyProfile
from app.services.merge import merge_results
from app.sources import ALL_SOURCES
from app.sources.base import Profile, SourceError, SourceErrorKind, SourceResult
from app.sources.orcid import (
    KEYWORDS,
    PUBLICATIONS,
    WORK_EXPERIENCE,
    OrcidOptions,
    OrcidSource,
    build_query,
    to_profile,
)
from app.sources.profiles import EDUCATION
from tests.helpers import ORCID_TOKEN, FakeOrcid, FakeTime, fixture_json, search_context, source_settings

SEARCH = fixture_json("orcid_expanded_search.json")
RECORDS = fixture_json("orcid_records.json")


def _settings(**overrides) -> Settings:
    values = {"orcid_client_id": "APP-NEPCLIENT", "orcid_client_secret": "nep-geheim-voor-tests"}
    values.update(overrides)
    return source_settings(**values)


async def _search(network: FakeOrcid, options: OrcidOptions, source: OrcidSource | None = None) -> SourceResult:
    async with search_context(network, _settings(), FakeTime()) as context:
        return await (source or OrcidSource()).search(options, context)


def _by_url(result: SourceResult) -> dict[str, Profile]:
    return {profile.profile_url: profile for profile in result.profiles}


# ---------- zoekvraag en verzoeken ----------


def test_query_quotes_terms_and_escapes_quotes() -> None:
    options = OrcidOptions(search_terms=["dierenarts", 'data "science"'], keywords=["epidemiologie"])

    assert build_query(options) == (
        'text:("dierenarts" OR "data \\"science\\""^10 OR ("data" AND "\\"science\\"")) AND keyword:("epidemiologie")'
    )


def test_query_finds_loose_words_but_ranks_the_exact_phrase_first() -> None:
    options = OrcidOptions(search_terms=["Inspecteur natuur", "Research & Development"])

    # Een los leesteken is geen woord; woorden als AND staan tussen aanhalingstekens en zijn dus geen operator.
    assert build_query(options) == (
        'text:("Inspecteur natuur"^10 OR ("Inspecteur" AND "natuur")'
        ' OR "Research & Development"^10 OR ("Research" AND "Development"))'
    )


def test_query_is_part_of_the_cache_key() -> None:
    options = OrcidOptions(search_terms=["Inspecteur natuur"])

    assert OrcidSource().cache_scope(options, _settings()) == build_query(options)


@pytest.mark.anyio
async def test_requests_use_the_token_and_ask_one_record_per_profile() -> None:
    network = FakeOrcid()

    await _search(network, OrcidOptions(search_terms=["dierenarts"], region="all"))

    token_request, search_request, *record_requests = network.requests
    assert token_request.method == "POST"
    assert b"grant_type=client_credentials" in token_request.content
    assert b"scope=%2Fread-public" in token_request.content
    assert str(search_request.url).startswith("https://pub.orcid.org/v3.0/expanded-search/")
    assert search_request.url.params["q"] == 'text:("dierenarts")'
    assert search_request.headers["Authorization"] == f"Bearer {ORCID_TOKEN}"
    assert search_request.headers["Accept"] == "application/vnd.orcid+json"
    assert sorted(r.url.path for r in record_requests) == [f"/v3.0/0000-0000-0000-000{n}/record" for n in (1, 2, 3, 4)]


@pytest.mark.anyio
async def test_token_is_fetched_only_once() -> None:
    network, source = FakeOrcid(), OrcidSource()
    options = OrcidOptions(search_terms=["dierenarts"])

    async with search_context(network, _settings(), FakeTime()) as context:
        await source.search(options, context)
        await source.search(options, context)

    assert network.paths().count("/oauth/token") == 1


@pytest.mark.anyio
async def test_search_pages_in_steps_of_200_up_to_max_results() -> None:
    many = {
        "num-found": 5000,
        "expanded-result": [{"orcid-id": f"0000-0000-0001-{n:04d}"} for n in range(5000)],
    }
    records = {item["orcid-id"]: {} for item in many["expanded-result"]}
    network = FakeOrcid(search=many, records=records)

    result = await _search(network, OrcidOptions(search_terms=["dierenarts"], region="all", max_results=1000))

    searches = [r for r in network.requests if r.url.path == "/v3.0/expanded-search/"]
    assert [(r.url.params["start"], r.url.params["rows"]) for r in searches] == [
        ("0", "200"),
        ("200", "200"),
        ("400", "200"),
        ("600", "200"),
        ("800", "200"),
    ]
    assert len(result.profiles) == 1000


def test_max_results_is_between_1_and_1000() -> None:
    assert OrcidOptions(search_terms=["x"]).max_results == 1000
    for wrong in (0, 1001):
        with pytest.raises(ValidationError):
            OrcidOptions(search_terms=["x"], max_results=wrong)


# ---------- profiel: huidige baan, werkervaring, e-mail ----------


def test_profile_has_current_job_and_full_work_history() -> None:
    item = SEARCH["expanded-result"][0]

    profile, country = to_profile(item, RECORDS[item["orcid-id"]])

    assert country == "NL"
    assert profile.profile_url == "https://orcid.org/0000-0000-0000-0001"
    assert profile.name == "Testpersoon Een"
    assert (profile.job_title, profile.company, profile.location) == (
        "Senior onderzoeker",
        "Instituut Voorbeeld",
        "Wageningen, Nederland",
    )
    # Alle functies, de lopende eerst en daarna van nieuw naar oud.
    assert profile.details[WORK_EXPERIENCE] == (
        "2019-03 – heden: Senior onderzoeker, Afdeling Dierziekten, Instituut Voorbeeld (Nederland)"
        " | 2016-09 – 2019-02: Postdoc, Universiteit Voorbeeld (Nederland)"
        " | 2012-01 – 2016-08: Dierenarts, Praktijk Fictief (België)"
    )
    assert profile.details[EDUCATION] == "2012 – 2016: PhD Diergeneeskunde, Universiteit Voorbeeld (Nederland)"
    assert profile.details[KEYWORDS] == "epidemiologie, voedselveiligheid"
    assert profile.details[PUBLICATIONS] == (
        "4 publicaties. Nieuwste: Verzonnen studie D (2024) | Verzonnen studie B (2023) | Verzonnen studie A (2021)"
    )
    assert profile.snippet == "Verzonnen biografie: onderzoek naar voedselveiligheid en dierziekten."


def test_email_is_kept_but_never_in_text_for_the_model() -> None:
    for item in SEARCH["expanded-result"][:2]:
        profile, _ = to_profile(item, RECORDS[item["orcid-id"]])
        assert "@" not in profile.snippet
        assert all("@" not in value for value in profile.details.values())

    first, _ = to_profile(SEARCH["expanded-result"][0], RECORDS["0000-0000-0000-0001"])
    second, _ = to_profile(SEARCH["expanded-result"][1], RECORDS["0000-0000-0000-0002"])
    assert first.email == "testpersoon.een@example.org"  # uit het record
    assert second.email == "voorbeeld.twee@example.org"  # alleen in het zoekresultaat


def test_without_record_only_search_data_and_no_country() -> None:
    profile, country = to_profile(SEARCH["expanded-result"][1], None)

    assert country == ""
    assert (profile.name, profile.company, profile.email) == (
        "Voorbeeld Twee",
        "Instituut Fictief",
        "voorbeeld.twee@example.org",
    )
    assert profile.details == {}


def test_country_from_address_when_there_is_no_job() -> None:
    profile, country = to_profile(SEARCH["expanded-result"][3], RECORDS["0000-0000-0000-0004"])

    assert country == "NL"
    assert profile.location == "Nederland"
    assert profile.job_title == ""


# ---------- filters ----------


@pytest.mark.anyio
async def test_region_nl_keeps_only_dutch_profiles() -> None:
    result = await _search(FakeOrcid(), OrcidOptions(search_terms=["dierenarts"], region="nl"))

    assert list(_by_url(result)) == ["https://orcid.org/0000-0000-0000-0001", "https://orcid.org/0000-0000-0000-0004"]
    assert result.skipped == 2
    assert result.warnings == []


@pytest.mark.anyio
async def test_region_eu_also_keeps_belgium_but_not_the_us() -> None:
    result = await _search(FakeOrcid(), OrcidOptions(search_terms=["dierenarts"], region="eu"))

    assert "https://orcid.org/0000-0000-0000-0002" in _by_url(result)
    assert "https://orcid.org/0000-0000-0000-0003" not in _by_url(result)


@pytest.mark.anyio
async def test_not_at_skips_current_employer() -> None:
    options = OrcidOptions(search_terms=["dierenarts"], region="nl", not_at=["instituut voorbeeld"])

    result = await _search(FakeOrcid(), options)

    assert list(_by_url(result)) == ["https://orcid.org/0000-0000-0000-0004"]
    assert result.skipped == 3


# ---------- fouten ----------


@pytest.mark.anyio
async def test_failed_record_gives_a_warning_not_an_error() -> None:
    network = FakeOrcid(record_status={"0000-0000-0000-0002": 500})

    result = await _search(network, OrcidOptions(search_terms=["dierenarts"], region="all"))

    assert len(result.profiles) == 4
    assert _by_url(result)["https://orcid.org/0000-0000-0000-0002"].details == {}
    assert result.warnings == [
        "Van 1 ORCID-profielen konden we de details niet ophalen; die staan erin zonder werkervaring."
    ]


@pytest.mark.anyio
async def test_failed_search_is_a_source_error() -> None:
    network = FakeOrcid()
    network.search_status = 500

    with pytest.raises(SourceError) as error:
        await _search(network, OrcidOptions(search_terms=["dierenarts"]))

    assert error.value.kind == SourceErrorKind.BAD_RESPONSE


@pytest.mark.anyio
async def test_without_client_it_searches_anonymously() -> None:
    network, settings = FakeOrcid(), _settings(orcid_client_id=None, orcid_client_secret=None)

    async with search_context(network, settings, FakeTime()) as context:
        assert OrcidSource().unavailable_reason(settings) is None
        assert await OrcidSource().down_reason(context) is None
        result = await OrcidSource().search(OrcidOptions(search_terms=["dierenarts"], region="nl"), context)

    assert "/oauth/token" not in network.paths()
    assert all("Authorization" not in request.headers for request in network.requests)
    assert len(result.profiles) == 2
    assert result.profiles[0].details[WORK_EXPERIENCE].startswith("2019-03 – heden")


@pytest.mark.anyio
async def test_half_configured_client_is_a_mistake() -> None:
    async with search_context(FakeOrcid(), _settings(orcid_client_secret=None), FakeTime()) as context:
        with pytest.raises(SourceError) as error:
            await OrcidSource().search(OrcidOptions(search_terms=["x"]), context)

    assert error.value.kind == SourceErrorKind.NOT_CONFIGURED
    assert "ORCID_CLIENT_SECRET" in error.value.message


# ---------- samenhang met de rest ----------


def test_orcid_is_a_known_source_and_follows_the_vacancy_region() -> None:
    source = next(source for source in ALL_SOURCES if source.id == "orcid")
    vacancy = VacancyProfile(vacancy_title="Dierenarts", search_terms=["dierenarts", "veterinarian"])

    assert source.options_for_vacancy(vacancy, "nl").region == "nl"
    assert source.options_for_vacancy(vacancy, "eu").region == "eu"
    assert source.options_for_vacancy(vacancy, "nl").search_terms == ["dierenarts", "veterinarian"]


def test_merge_fills_in_a_missing_email() -> None:
    url = "https://orcid.org/0000-0000-0000-0001"
    without = SourceResult(profiles=[Profile(profile_url=url, name="Testpersoon Een")], query="", provider="a")
    with_email = SourceResult(
        profiles=[Profile(profile_url=url, email="testpersoon.een@example.org")], query="", provider="b"
    )

    [merged] = merge_results([("a", without), ("b", with_email)])

    assert merged.profile.email == "testpersoon.een@example.org"
