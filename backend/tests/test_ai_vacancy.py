"""Van vacature naar zoekprofiel met het taalmodel: wat erin gaat, wat eruit komt, en wat er gebeurt als het mislukt.
Tegen een nep-Open WebUI, met verzonnen vacatures."""

import json
import logging
from pathlib import Path

import httpx2
import pytest

from app.ai.openwebui import AiError, AiErrorKind
from app.ai.vacancy import MAX_INPUT_CHARS, PROMPT_VERSION, SYSTEM_PROMPTS, AiOutcome, analyze_vacancy
from app.core.logging import JsonFormatter
from app.schemas.searches import Region
from tests.helpers import TEST_MODEL, FakeOpenWebUI, openwebui_client

pytestmark = pytest.mark.anyio

FIXTURES = Path(__file__).parent / "fixtures" / "vacatures"
INSPECTOR = (FIXTURES / "inspecteur_natuur.txt").read_text(encoding="utf-8")


def _answer(**values) -> dict:
    """Een antwoord van het model in de afgesproken vorm."""
    answer = {
        "vacancyTitle": "Inspecteur natuur (36 uur)",
        "searchTerms": ["Inspecteur natuur"],
        "requirements": [_requirement("Je hebt een hbo-opleiding Bos- en natuurbeheer.", "education")],
        "educationLevel": "hbo",
    }
    answer.update(values)
    return answer


def _requirement(label: str, kind: str = "other", must_have: bool = True) -> dict:
    return {"label": label, "kind": kind, "mustHave": must_have}


async def _analyze(server: FakeOpenWebUI, text: str = INSPECTOR, region: Region = "nl") -> AiOutcome:
    async with openwebui_client(server) as client:
        return await analyze_vacancy(client, text, region)


# ---------- wat naar het model gaat ----------


async def test_whole_vacancy_goes_to_the_model_between_vacancy_tags() -> None:
    server = FakeOpenWebUI(_answer())

    await _analyze(server, "  Inspecteur natuur  \n\n\nWat vragen wij\n- hbo   \n")

    [body] = server.chat_bodies()
    system, user = (message["content"] for message in body["messages"])
    assert system == SYSTEM_PROMPTS["nl"]
    assert user == "<vacancy>\nInspecteur natuur\nWat vragen wij\n- hbo\n</vacancy>"
    # De vorm van het antwoord ligt vast: het model kan er geen velden bij verzinnen.
    schema = body["response_format"]["json_schema"]["schema"]
    assert set(schema["properties"]) == {"vacancyTitle", "searchTerms", "requirements", "educationLevel"}
    assert schema["additionalProperties"] is False


async def test_eu_asks_for_english_terms_in_the_prompt_and_the_schema() -> None:
    server = FakeOpenWebUI(_answer(searchTermsEnglish=["Nature inspector"]))

    await _analyze(server, region="eu")

    [body] = server.chat_bodies()
    assert body["messages"][0]["content"] == SYSTEM_PROMPTS["eu"]
    assert "searchTermsEnglish" in SYSTEM_PROMPTS["eu"] and "searchTermsEnglish" not in SYSTEM_PROMPTS["nl"]
    assert all("{{" not in prompt for prompt in SYSTEM_PROMPTS.values())
    assert "searchTermsEnglish" in body["response_format"]["json_schema"]["schema"]["required"]


async def test_very_long_vacancy_is_cut_off() -> None:
    server = FakeOpenWebUI(_answer())

    await _analyze(server, "woord " * 10_000)

    [body] = server.chat_bodies()
    user = body["messages"][1]["content"]
    assert len(user) == len("<vacancy>\n\n</vacancy>") + MAX_INPUT_CHARS


# ---------- wat eruit komt ----------


async def test_answer_becomes_a_profile_with_the_best_search_term_first() -> None:
    server = FakeOpenWebUI(
        _answer(
            searchTerms=[
                "Inspecteur natuur",
                "Toezichthouder natuur",
                "inspecteur  natuur",
                "x",
                "een hele lange zin met veel te veel woorden erin",
                "Nature inspector",
                "Boswachter",
                "Handhaver natuur",
                "Groene boa",
            ],
            requirements=[
                _requirement("Je hebt een hbo-opleiding Bos- en natuurbeheer.", "education"),
                _requirement("  Je hebt   rijbewijs B. ", "certification"),
                _requirement("je hebt rijbewijs b.", "certification"),
                _requirement("Ervaring met dierenwelzijn is een pré.", "experience", must_have=False),
            ],
        )
    )

    outcome = await _analyze(server)

    profile = outcome.profile
    assert outcome.model_version == f"{TEST_MODEL} · {PROMPT_VERSION}"
    assert profile.vacancy_title == "Inspecteur natuur (36 uur)"
    # Volgorde van het model blijft; dubbelen, te korte en te lange termen vallen weg; max. 5.
    assert profile.search_terms == [
        "Inspecteur natuur",
        "Toezichthouder natuur",
        "Nature inspector",
        "Boswachter",
        "Handhaver natuur",
    ]
    assert [(r.label, r.kind, r.must_have) for r in profile.requirements] == [
        ("Je hebt een hbo-opleiding Bos- en natuurbeheer.", "education", True),
        ("Je hebt rijbewijs B.", "certification", True),
        ("Ervaring met dierenwelzijn is een pré.", "experience", False),
    ]
    assert profile.education_level == "hbo"


async def test_english_terms_are_cleaned_and_kept_apart() -> None:
    english = ["Nature  inspector", "inspecteur natuur", "nature inspector", "x", "A", "Ranger", "Warden"]
    english += ["Wildlife officer", "Forest officer", "Game warden"]

    profile = (await _analyze(FakeOpenWebUI(_answer(searchTermsEnglish=english)), region="eu")).profile

    assert profile.search_terms == ["Inspecteur natuur"]
    # Zonder dubbelen (ook niet met de Nederlandse) en te korte termen; max. 5.
    assert profile.search_terms_english == [
        "Nature inspector",
        "Ranger",
        "Warden",
        "Wildlife officer",
        "Forest officer",
    ]


async def test_missing_english_terms_do_not_fail_the_analysis() -> None:
    profile = (await _analyze(FakeOpenWebUI(_answer()), region="eu")).profile

    assert (profile.search_terms, profile.search_terms_english) == (["Inspecteur natuur"], [])


async def test_at_most_twenty_requirements_and_long_labels_are_shortened() -> None:
    requirements = [_requirement(f"Eis nummer {n}") for n in range(25)]
    requirements[0] = _requirement("lang " * 100)
    server = FakeOpenWebUI(_answer(requirements=requirements, vacancyTitle=" "))

    profile = (await _analyze(server)).profile

    assert len(profile.requirements) == 20
    assert len(profile.requirements[0].label) <= 300 and profile.requirements[0].label.endswith("…")
    # Zonder titel van de vacature: de beste zoekterm.
    assert profile.vacancy_title == "Inspecteur natuur"


@pytest.mark.parametrize(
    ("answer", "message"),
    [
        (_answer(searchTerms=[]), "Het taalmodel vond geen functietitel om op te zoeken."),
        (_answer(searchTerms=["x", " "]), "Het taalmodel vond geen functietitel om op te zoeken."),
        (_answer(requirements=[]), "Het taalmodel vond geen eisen in de vacature."),
        (_answer(requirements=[_requirement("   ")]), "Het taalmodel vond geen eisen in de vacature."),
    ],
)
async def test_answer_without_search_term_or_requirements_is_an_error(answer: dict, message: str) -> None:
    with pytest.raises(AiError) as caught:
        await _analyze(FakeOpenWebUI(answer))

    assert (caught.value.kind, caught.value.message) == (AiErrorKind.BAD_RESPONSE, message)


# ---------- als het mislukt ----------


@pytest.mark.parametrize(
    ("server", "message"),
    [
        (FakeOpenWebUI(status=500), "Het taalmodel gaf een fout (HTTP 500)."),
        (FakeOpenWebUI("geen json"), "Het taalmodel gaf geen geldig antwoord."),
        (
            FakeOpenWebUI({"searchTerms": ["Inspecteur"]}),
            "Het antwoord van het taalmodel had niet de afgesproken vorm.",
        ),
        (
            FakeOpenWebUI(_answer(requirements=[_requirement("x", kind="verzonnen-soort")])),
            "Het antwoord van het taalmodel had niet de afgesproken vorm.",
        ),
        (FakeOpenWebUI(error=httpx2.ConnectError("geweigerd")), "Kan Open WebUI niet bereiken."),
        (FakeOpenWebUI(error=httpx2.ReadTimeout("te laat")), "Het taalmodel gaf geen antwoord binnen 3 minuten."),
    ],
)
async def test_failure_is_an_error_with_a_dutch_message(
    server: FakeOpenWebUI, message: str, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)

    with pytest.raises(AiError) as caught:
        await _analyze(server)

    assert caught.value.message == message
    failed = next(r for r in caplog.records if getattr(r, "fields", {}).get("event") == "ai.vacancy_profile")
    assert failed.fields["outcome"] == "failed"


async def test_logs_have_no_text_of_the_vacancy_or_the_answer(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    server = FakeOpenWebUI(_answer(searchTerms=["Inspecteur natuur", "Nature inspector"]))

    await _analyze(server)

    lines = [JsonFormatter().format(record) for record in caplog.records]
    entry = next(json.loads(line) for line in lines if '"ai.vacancy_profile"' in line)
    assert {
        key: entry[key]
        for key in ("model", "promptVersion", "outcome", "promptTokens", "outputTokens", "searchTermCount")
    } == {
        "model": TEST_MODEL,
        "promptVersion": PROMPT_VERSION,
        "outcome": "used",
        "promptTokens": 321,
        "outputTokens": 123,
        "searchTermCount": 2,
    }
    for forbidden in ("Inspecteur", "inspector", "hbo-opleiding", "natuurbeheer", "Provincie"):
        assert not any(forbidden in line for line in lines), forbidden
