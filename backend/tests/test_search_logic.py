"""Logica van zoekopdrachten zonder database: zoekprofiel naar zoekopdracht, samenvoegen, week tellen en invoer."""

import logging
import uuid
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.schemas.candidates import CandidateUpdate
from app.schemas.vacancies import VacancyProfile
from app.services.candidates import iso_week, recent_weeks
from app.services.error_log import ErrorLog
from app.services.merge import country_of, headline, merge_results, source_label
from app.services.searches import SearchJobs, SearchRuntime, execute_search
from app.services.vacancy_profile import normalize_profile
from app.sources.base import Profile, SourceResult
from app.sources.exa import ExaSource
from app.sources.linkedin_xray import LinkedInXraySource, build_query
from app.sources.orcid import OrcidSource
from tests.helpers import source_settings

# ---------- zoekprofiel naar zoekopdracht ----------


def _profile(*terms: str, **values) -> VacancyProfile:
    return VacancyProfile(vacancy_title=terms[0], search_terms=list(terms), **values)


def test_profile_needs_at_least_one_search_term() -> None:
    with pytest.raises(ValidationError):
        VacancyProfile(vacancy_title="Inspecteur natuur", search_terms=[])


def test_stored_profile_from_before_the_search_terms_is_still_read() -> None:
    # Zo bewaarde een zoekopdracht het profiel vóór de zoektermen (searches.criteria).
    old = {
        "vacancyTitle": "Inspecteur natuur (36 uur)",
        "jobTitle": "Inspecteur natuur",
        "alternativeTitles": ["Toezichthouder natuur"],
        "keywords": ["BOA"],
        "requirements": [{"label": "Hbo-opleiding", "kind": "education", "mustHave": True}],
        "educationLevel": "hbo",
    }

    profile = VacancyProfile.model_validate(old)

    assert profile.search_terms == ["Inspecteur natuur", "Toezichthouder natuur"]
    assert (len(profile.requirements), profile.education_level) == (1, "hbo")


def test_checked_profile_is_normalized_but_keeps_the_order() -> None:
    profile = _profile(
        "Inspecteur  natuur",
        "Toezichthouder natuur",
        "inspecteur natuur",
        requirements=[
            {"label": "Rijbewijs  B", "kind": "certification"},
            {"label": "rijbewijs b", "kind": "certification"},
        ],
    )

    normalized = normalize_profile(profile)

    assert normalized.search_terms == ["Inspecteur natuur", "Toezichthouder natuur"]
    assert [r.label for r in normalized.requirements] == ["Rijbewijs B"]


def test_each_source_turns_the_profile_and_region_into_its_own_options() -> None:
    xray_nl = LinkedInXraySource().options_for_vacancy(_profile("Inspecteur natuur"), "nl")
    xray_eu = LinkedInXraySource().options_for_vacancy(_profile("Inspecteur natuur"), "eu")
    exa_nl = ExaSource().options_for_vacancy(_profile("Dierenarts"), "nl")
    exa_eu = ExaSource().options_for_vacancy(_profile("Dierenarts"), "eu")

    assert build_query(xray_nl, for_api=True).endswith("site:nl.linkedin.com/in")
    assert build_query(xray_eu, for_api=True).endswith("site:linkedin.com/in")
    assert (exa_nl.query, exa_nl.country) == ("Dierenarts die werkt in Nederland", "NL")
    assert (exa_eu.query, exa_eu.country) == ("Dierenarts die werkt in Europa", "all")


def test_xray_searches_on_all_search_terms_and_exa_on_the_best_two_with_the_level() -> None:
    profile = _profile(
        "Inspecteur natuur",
        "Toezichthouder natuur",
        "Nature inspector",
        requirements=[{"label": "BOA-bevoegdheid", "kind": "certification"}],
        education_level="hbo",
    )

    xray = LinkedInXraySource().options_for_vacancy(profile, "nl")
    exa = ExaSource().options_for_vacancy(profile, "nl")

    # Eisen maken een X-ray-zoekopdracht te smal: alleen de zoektermen (OF), in volgorde.
    assert (xray.job_titles, xray.keywords, xray.certifications) == (
        ["Inspecteur natuur", "Toezichthouder natuur", "Nature inspector"],
        [],
        [],
    )
    assert exa.query == "Inspecteur natuur of Toezichthouder natuur die werkt in Nederland, met hbo-niveau"


def test_eu_search_uses_dutch_and_english_terms_and_nl_only_the_dutch() -> None:
    dutch = ["Inspecteur natuur", "Toezichthouder natuur", "Boswachter", "Handhaver natuur", "Groene boa"]
    english = ["Nature inspector", "Ranger", "boswachter", "Wildlife officer", "Forest officer"]
    profile = _profile(*dutch, search_terms_english=english)
    mixed = ["Inspecteur natuur", "Nature inspector", "Toezichthouder natuur", "Ranger", "Boswachter"]
    mixed += ["Handhaver natuur", "Wildlife officer", "Groene boa", "Forest officer"]

    for source, field in ((LinkedInXraySource(), "job_titles"), (OrcidSource(), "search_terms")):
        assert getattr(source.options_for_vacancy(profile, "nl"), field) == dutch
        assert getattr(source.options_for_vacancy(profile, "eu"), field) == mixed
    assert ExaSource().options_for_vacancy(profile, "eu").query == (
        "Inspecteur natuur of Nature inspector die werkt in Europa"
    )
    assert normalize_profile(profile).search_terms_english == ["Nature inspector", "Ranger", *english[3:]]


def test_xray_drops_the_last_terms_when_the_query_gets_too_long() -> None:
    dutch = [f"functie met vier woorden{n}" for n in range(5)]
    english = [f"title with four words{n}" for n in range(5)]
    profile = _profile(*dutch, search_terms_english=english)

    titles = LinkedInXraySource().options_for_vacancy(profile, "eu").job_titles

    assert titles == [dutch[0], english[0], dutch[1], english[1], dutch[2], english[2]]


# ---------- samenvoegen ----------


def _result(*profiles: Profile, query: str = "q") -> SourceResult:
    return SourceResult(profiles=list(profiles), query=query, provider="nep")


def test_same_profile_from_two_sources_is_merged_on_the_link_not_the_name() -> None:
    xray = Profile(
        profile_url="https://nl.linkedin.com/in/fictief-testprofiel-1",
        name="Testpersoon Een",
        job_title="Inspecteur",
        snippet="kort",
    )
    exa = Profile(
        profile_url="https://www.linkedin.com/in/Fictief-Testprofiel-1",
        name="Andere Schrijfwijze",
        company="Provincie Voorbeeld",
        snippet="een veel langer fragment uit Exa",
        details={"Opleiding": "Bachelor, Fictieve Hogeschool"},
    )
    namesake = Profile(profile_url="https://nl.linkedin.com/in/fictief-testprofiel-9", name="Testpersoon Een")

    [first, second] = merge_results([("linkedin-xray", _result(xray, namesake)), ("exa", _result(exa))])

    # Lege velden aangevuld, de langste tekst wint; de naam van de eerste bron blijft.
    assert (first.profile.name, first.profile.job_title, first.profile.company) == (
        "Testpersoon Een",
        "Inspecteur",
        "Provincie Voorbeeld",
    )
    assert first.profile.snippet == "een veel langer fragment uit Exa"
    assert first.profile.details == {"Opleiding": "Bachelor, Fictieve Hogeschool"}
    assert [source for source, _ in first.sources] == ["linkedin-xray", "exa"]
    # Dezelfde naam met een andere link blijft een ander mens.
    assert second.profile.profile_url.endswith("fictief-testprofiel-9")


def test_country_headline_and_source_label() -> None:
    linkedin_nl = Profile(profile_url="https://nl.linkedin.com/in/x", location="Utrecht")
    exa_be = Profile(profile_url="https://www.linkedin.com/in/y", location="Gent, België")
    unknown = Profile(profile_url="https://fictief.example/over-mij", location="Ergens")

    assert [country_of(p) for p in (linkedin_nl, exa_be, unknown)] == ["Nederland", "België", ""]
    assert headline("Inspecteur", "Provincie Voorbeeld") == "Inspecteur bij Provincie Voorbeeld"
    assert headline("", "Provincie Voorbeeld") == "Provincie Voorbeeld"
    assert source_label("https://nl.linkedin.com/in/x") == "LinkedIn-profiel"
    assert source_label("https://orcid.org/0000-0000-0000-0001") == "ORCID-profiel"
    assert source_label("https://www.fictief.example/over-mij") == "Website (fictief.example)"


# ---------- besluiten ----------


@pytest.mark.parametrize(
    ("moment", "week"),
    [
        # Zondagavond laat in Nederland is in UTC nog zondag: dezelfde week.
        (datetime(2026, 11, 15, 22, 30, tzinfo=UTC), "2026-W46"),
        # Maandag 00:30 in Nederland is in UTC nog zondag: toch al de nieuwe week.
        (datetime(2026, 11, 15, 23, 30, tzinfo=UTC), "2026-W47"),
        (datetime(2027, 1, 1, 12, 0, tzinfo=UTC), "2026-W53"),
    ],
)
def test_decisions_are_counted_per_iso_week_in_dutch_time(moment: datetime, week: str) -> None:
    assert iso_week(moment) == week


def test_model_quality_shows_the_last_eight_weeks_oldest_first_across_the_new_year() -> None:
    # Woensdag 6 januari 2027. 2026 heeft een week 53.
    assert recent_weeks(datetime(2027, 1, 6, 12, 0, tzinfo=UTC)) == [
        "2026-W47",
        "2026-W48",
        "2026-W49",
        "2026-W50",
        "2026-W51",
        "2026-W52",
        "2026-W53",
        "2027-W01",
    ]


def test_summer_time_does_not_skip_a_week() -> None:
    # Maandag 12 april 2027, 00:30 zomertijd (in UTC nog zondag). Acht weken terug was het wintertijd.
    weeks = recent_weeks(datetime(2027, 4, 11, 22, 30, tzinfo=UTC))

    assert weeks == [f"2027-W{week:02d}" for week in range(8, 16)]


@pytest.mark.parametrize("values", [{}, {"decision": "misschien"}, {"decision": "open"}, {"onbekend": 1}])
def test_candidate_update_needs_a_valid_decision_or_mail(values: dict) -> None:
    with pytest.raises(ValidationError):
        CandidateUpdate.model_validate(values)


def test_candidate_update_accepts_a_mail_without_decision() -> None:
    assert CandidateUpdate.model_validate({"mailDraft": "Beste kandidaat, ..."}).decision is None


# ---------- storing ----------


def _database_gone():
    raise OSError("database weg")


@pytest.mark.anyio
async def test_search_ends_cleanly_when_the_database_is_gone(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    runtime = SearchRuntime(
        settings=source_settings(),
        session_factory=_database_gone,
        context=None,
        cache=None,
        jobs=SearchJobs(),
        error_log=ErrorLog(_database_gone, retention_days=180),
    )

    # Geen uitzondering naar buiten: de zoekopdracht blijft op 'running' tot het opruimen (fail_stalled).
    vacancy = VacancyProfile(vacancy_title="Inspecteur natuur", search_terms=["Inspecteur natuur"])
    await execute_search(runtime, uuid.uuid4(), plans=[], vacancy=vacancy)

    events = [getattr(record, "fields", {}).get("event") for record in caplog.records]
    assert {"search.unhandled_error", "search.mark_failed_failed", "search.finished"} <= set(events)
