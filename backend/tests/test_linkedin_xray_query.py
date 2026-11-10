"""LinkedIn X-ray: zoekopdracht bouwen, opties controleren en resultaten verwerken (zonder netwerk)."""

import pytest
from pydantic import ValidationError

from app.sources.linkedin_xray import (
    LinkedInXrayOptions,
    build_query,
    engine_warning,
    manual_search_links,
    or_group,
    parse_result,
    quote,
)
from app.sources.profiles import profile_key

# ---------- zoekopdracht ----------


def test_manual_query_has_the_same_form_as_the_script() -> None:
    # Voorbeeld uit de uitleg van linkedin_zoeken.py (zoals recruitin.net).
    options = LinkedInXrayOptions(keywords=["inspecteur natuur"])

    assert build_query(options, for_api=False) == (
        '"inspecteur natuur" -intitle:"profiles" -inurl:"dir/" site:nl.linkedin.com/in/ OR site:nl.linkedin.com/pub/'
    )


def test_api_query_combines_all_options_in_script_order() -> None:
    options = LinkedInXrayOptions(
        job_titles=["boa"],
        keywords=["natuur", "groen"],
        exclude=["stage"],
        companies=["NVWA", "Staatsbosbeheer"],
        certifications=["BOA"],
        education="master",
        country="all",
    )

    assert build_query(options, for_api=True) == (
        '"boa" "natuur" "groen" ("NVWA" OR "Staatsbosbeheer") "BOA" ("master" OR "MSc" OR "MA" OR "drs" OR "ir") '
        '-"stage" -intitle:"profiles" -inurl:"dir/" site:linkedin.com/in'
    )


def test_several_job_titles_become_an_or_group() -> None:
    assert or_group(["inspecteur", "toezichthouder"]) == '("inspecteur" OR "toezichthouder")'
    assert or_group(["inspecteur"]) == '"inspecteur"'
    assert or_group([]) == ""


def test_quotes_in_a_term_are_normalised() -> None:
    assert quote('"groene boa') == '"groene boa"'
    assert quote('"natuur"') == '"natuur"'


def test_manual_links_open_the_same_search_in_google_and_bing() -> None:
    links = manual_search_links(LinkedInXrayOptions(keywords=["inspecteur natuur"]))

    assert links["Google"].startswith("https://www.google.com/search?q=%22inspecteur+natuur%22")
    assert links["Bing"].startswith("https://www.bing.com/search?q=%22inspecteur+natuur%22")


# ---------- opties ----------


def test_options_need_a_job_title_or_keyword() -> None:
    with pytest.raises(ValidationError, match="Vul minstens een functietitel of een trefwoord in"):
        LinkedInXrayOptions(exclude=["stage"])


@pytest.mark.parametrize(
    "values",
    [
        {"keywords": ["natuur"], "maxResults": 201},
        {"keywords": ["natuur"], "country": "xx"},
        {"keywords": ["natuur"], "onbekend": True},
        {"keywords": [""]},
        {"keywords": ["natuur"] * 11},
    ],
)
def test_invalid_options_are_refused(values: dict) -> None:
    with pytest.raises(ValidationError):
        LinkedInXrayOptions.model_validate(values)


def test_options_accept_camel_case_json_with_script_defaults() -> None:
    options = LinkedInXrayOptions.model_validate({"jobTitles": ["dierenarts"], "maxResults": 10})

    assert options.job_titles == ["dierenarts"]
    assert options.max_results == 10
    assert (options.country, options.education, options.provider) == ("nl", "any", "auto")


# ---------- resultaten verwerken ----------


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        (
            "Testpersoon Een - Inspecteur - Provincie Voorbeeld | LinkedIn",
            ("Testpersoon Een", "Inspecteur", "Provincie Voorbeeld"),
        ),
        ("Voorbeeld Twee – Groene boa · LinkedIn", ("Voorbeeld Twee", "Groene boa", "")),
        (
            "Fictief Drie - Toezichthouder - Gemeente - Voorbeeld …",
            ("Fictief Drie", "Toezichthouder", "Gemeente - Voorbeeld"),
        ),
        ("<b>Testpersoon</b> Vier | LinkedIn", ("Testpersoon Vier", "", "")),
        ("", ("", "", "")),
    ],
)
def test_title_gives_name_job_title_and_company(title: str, expected: tuple[str, str, str]) -> None:
    profile = parse_result(title, "https://nl.linkedin.com/in/fictief-testprofiel-1", "")

    assert (profile.name, profile.job_title, profile.company) == expected


@pytest.mark.parametrize(
    ("snippet", "location"),
    [
        ("Locatie: Utrecht · 300+ connecties", "Utrecht"),
        ("Inspecteur.\nLocation: Arnhem\nMeer tekst", "Arnhem"),
        ("Location: <strong>Den Haag</strong> | 500+", "Den Haag"),
        ("Geen plaats genoemd", ""),
    ],
)
def test_location_comes_from_the_snippet(snippet: str, location: str) -> None:
    assert parse_result("Naam | LinkedIn", "https://nl.linkedin.com/in/x", snippet).location == location


def test_snippet_and_link_are_cleaned_up() -> None:
    profile = parse_result(
        "Naam | LinkedIn", "http://nl.linkedin.com/in/fictief-testprofiel-2/?trk=x#boven", "<b>Groene</b>\n boa"
    )

    assert profile.profile_url == "https://nl.linkedin.com/in/fictief-testprofiel-2"
    assert profile.snippet == "Groene boa"


@pytest.mark.parametrize(
    ("url", "key"),
    [
        ("https://nl.linkedin.com/in/fictief-testprofiel-1", "linkedin:in/fictief-testprofiel-1"),
        ("http://linkedin.com/in/Fictief-Testprofiel-1/", "linkedin:in/fictief-testprofiel-1"),
        ("https://www.linkedin.com/in/fictief-testprofiel-1/details/experience", "linkedin:in/fictief-testprofiel-1"),
        ("https://nl.linkedin.com/in/test%C3%A9", "linkedin:in/testé"),
        ("https://www.linkedin.com/pub/fictief/1a/2b/3c", "linkedin:pub/fictief/1a/2b/3c"),
        ("https://www.linkedin.com/company/fictief-bedrijf", None),
        ("https://nl.linkedin.com/jobs/view/0000", None),
        ("https://www.linkedin.com/posts/fictief_activity-0000", None),
        ("https://example.org/?u=linkedin.com/in/fictief", None),
        ("https://linkedin.com.example.org/in/fictief", None),
        ("", None),
    ],
)
def test_profile_key_recognises_the_same_profile(url: str, key: str | None) -> None:
    assert profile_key(url) == key


@pytest.mark.parametrize(
    ("engine", "reason", "warning"),
    [
        (
            "duckduckgo",
            "CAPTCHA",
            "Zoekmachine DuckDuckGo werkte niet (vraagt om een CAPTCHA). Probeer het over een uur opnieuw.",
        ),
        (
            "bing",
            "Suspended: access denied",
            "Zoekmachine Bing werkte niet (toegang geweigerd). Probeer het over een uur opnieuw.",
        ),
        ("bing", "timeout", "Zoekmachine Bing werkte niet (reageerde niet op tijd)."),
        ("qwant", "unexpected crash", "Zoekmachine qwant werkte niet (fout bij de zoekmachine)."),
    ],
)
def test_engine_warning_explains_what_happened(engine: str, reason: str, warning: str) -> None:
    assert engine_warning(engine, reason) == warning
