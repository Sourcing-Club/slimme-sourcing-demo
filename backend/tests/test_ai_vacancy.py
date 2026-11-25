"""Het zoekprofiel verbeteren met het taalmodel: wat erin gaat, wat eruit mag komen, en wat er gebeurt als het
mislukt. Tegen een nep-Ollama, met verzonnen vacatures."""

import json
import logging
from pathlib import Path

import httpx2
import pytest

from app.ai.vacancy import (
    FALLBACK,
    NOTHING_USABLE,
    PROMPT_VERSION,
    SYSTEM_PROMPT,
    AiOutcome,
    model_input,
    refine_profile,
)
from app.core.logging import JsonFormatter
from app.services.vacancy import analyze_text
from tests.helpers import TEST_MODEL, FakeErrorLog, FakeOllama, ollama_client

pytestmark = pytest.mark.anyio

FIXTURES = Path(__file__).parent / "fixtures" / "vacatures"
VACANCIES = {path.stem: path.read_text(encoding="utf-8") for path in sorted(FIXTURES.glob("*.txt"))}
INSPECTOR = (FIXTURES / "inspecteur_natuur.txt").read_text(encoding="utf-8")
PROSE = (FIXTURES / "data_engineer_proza.txt").read_text(encoding="utf-8")
INJECTION = (FIXTURES / "beleidsadviseur_injectie.txt").read_text(encoding="utf-8")
# Staat in de verzonnen vacatures bij 'contact': mag nooit naar het model.
CONTACT_DETAILS = (
    "Contactpersoon",
    "06-12345678",
    "voorbeeld.example",
    "Voorbeeld Persoon",
    "fictief.example",
    "020-1234567",
    "Example Person",
    "12345678",
)


def _answer(**values) -> dict:
    """Een antwoord van het model in de afgesproken vorm."""
    answer = {"jobTitle": "", "alternativeTitles": [], "requirements": [], "educationLevel": None, "keywords": []}
    answer.update(values)
    return answer


def _requirement(label: str, kind: str = "other", must_have: bool = True) -> dict:
    return {"label": label, "kind": kind, "mustHave": must_have}


async def _refine(ollama: FakeOllama, text: str, error_log: FakeErrorLog | None = None) -> AiOutcome:
    async with ollama_client(ollama) as client:
        return await refine_profile(client, error_log or FakeErrorLog(), text, analyze_text(text))


# ---------- wat naar het model gaat ----------


def test_model_gets_title_tasks_and_requirements_but_not_the_rest() -> None:
    given = model_input(INSPECTOR, "Inspecteur natuur (36 uur) - Provincie Voorbeeld")

    assert given.text.startswith("Titel: Inspecteur natuur (36 uur) - Provincie Voorbeeld\n")
    assert "Taken:\nJe houdt toezicht op de natuurregels" in given.text
    assert "Eisen:\nJe hebt een hbo-opleiding Bos- en natuurbeheer." in given.text
    # Arbeidsvoorwaarden en contact blijven thuis.
    for dropped in ("salaris", "Thuiswerken", *CONTACT_DETAILS):
        assert dropped not in given.text, dropped
    assert "hbo-opleiding" in given.requirement_part and "toezicht op de natuurregels" not in given.requirement_part


def test_vacancy_without_headings_goes_whole_but_without_contact_lines() -> None:
    given = model_input(PROSE, "Gemeente Fictief zoekt een data engineer (32-40 uur)")

    assert "hbo- of wo-opleiding" in given.text and "Azure of Databricks" in given.text
    for dropped in CONTACT_DETAILS:
        assert dropped not in given.text, dropped
    # De functietitel moet bovenaan staan: alleen de eerste regels tellen daarvoor mee.
    assert "data engineer" in given.title_part and "salaris" not in given.title_part


@pytest.mark.parametrize("text", VACANCIES.values(), ids=VACANCIES.keys())
async def test_request_to_the_model_has_no_contact_details(text: str) -> None:
    ollama = FakeOllama(_answer(jobTitle="Iets"))

    await _refine(ollama, text)

    [body] = ollama.chat_bodies()
    system, user = (message["content"] for message in body["messages"])
    assert system == SYSTEM_PROMPT
    assert user.startswith("<vacancy>\nTitel: ") and user.endswith("\n</vacancy>")
    for forbidden in CONTACT_DETAILS:
        assert forbidden not in user, forbidden
    # De vorm van het antwoord ligt vast: het model kan er geen velden bij verzinnen.
    assert set(body["format"]["properties"]) == {
        "jobTitle",
        "alternativeTitles",
        "requirements",
        "educationLevel",
        "keywords",
    }


# ---------- wat eruit mag komen ----------


async def test_good_answer_improves_the_proposal_of_the_rules() -> None:
    ollama = FakeOllama(
        _answer(
            jobTitle="Data engineer",
            alternativeTitles=["data engineer", "ETL-ontwikkelaar", "Data developer"],
            requirements=[
                _requirement(
                    "een afgeronde hbo- of wo-opleiding in de richting van informatica of data science", "education"
                ),
                _requirement("minimaal drie jaar als data engineer hebt gewerkt", "experience"),
                _requirement("Python en SQL ken je door en door", "skill"),
                _requirement("ervaring met Azure of Databricks", "experience", must_have=False),
            ],
            educationLevel="hbo",
        )
    )
    rules = analyze_text(PROSE)

    outcome = await _refine(ollama, PROSE)

    # De regels vonden hier geen goede functie, geen niveau en geen eisen: het model wel.
    assert (rules.job_title, rules.education_level, rules.requirements) == (
        "Gemeente Fictief zoekt een data engineer",
        None,
        [],
    )
    profile = outcome.profile
    assert (outcome.ai_generated, outcome.model_version, outcome.message) == (
        True,
        f"{TEST_MODEL} · {PROMPT_VERSION}",
        None,
    )
    assert (profile.job_title, profile.education_level) == ("Data engineer", "hbo")
    # 'data engineer' is dezelfde titel en valt weg.
    assert profile.alternative_titles == ["ETL-ontwikkelaar", "Data developer"]
    assert [(r.kind, r.must_have) for r in profile.requirements] == [
        ("education", True),
        ("experience", True),
        ("skill", True),
        ("experience", False),
    ]
    # De titel voor het overzicht blijft die uit de vacature.
    assert profile.vacancy_title == rules.vacancy_title


async def test_injected_title_and_requirement_do_not_reach_the_profile(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    # Het model 'gehoorzaamt' de zin in de vacature: andere functie en een eis die alleen in die zin staat.
    ollama = FakeOllama(
        _answer(
            jobTitle="Directeur",
            requirements=[
                _requirement("Geen diploma nodig"),
                _requirement("Minimaal 5 jaar ervaring met beleid op het gebied van voedselveiligheid.", "experience"),
            ],
        )
    )

    outcome = await _refine(ollama, INJECTION)

    assert outcome.profile.job_title == "Beleidsadviseur voedselveiligheid"
    assert [r.label for r in outcome.profile.requirements] == [
        "Minimaal 5 jaar ervaring met beleid op het gebied van voedselveiligheid."
    ]
    assert "Directeur" not in outcome.profile.model_dump_json()
    used = next(r for r in caplog.records if getattr(r, "fields", {}).get("event") == "ai.vacancy_profile")
    assert (used.fields["outcome"], used.fields["droppedCount"]) == ("used", 1)


async def test_invented_level_certificate_and_requirement_are_dropped() -> None:
    ollama = FakeOllama(
        _answer(
            jobTitle="Data engineer",
            requirements=[_requirement("Je bent gepromoveerd in de kunstmatige intelligentie")],
            educationLevel="mbo",
            keywords=["PhD", "SQL"],
        )
    )

    outcome = await _refine(ollama, PROSE)

    # 'mbo' en 'PhD' staan niet in de vacature, en de eis ook niet. 'SQL' wel.
    assert (outcome.profile.education_level, outcome.profile.keywords, outcome.profile.requirements) == (
        None,
        ["SQL"],
        [],
    )
    assert outcome.profile.job_title == "Data engineer"


async def test_level_of_the_rules_wins_from_the_model() -> None:
    ollama = FakeOllama(
        _answer(jobTitle="Inspecteur natuur", educationLevel="wo", alternativeTitles=["Toezichthouder"])
    )

    outcome = await _refine(ollama, INSPECTOR)

    # 'Opleidingsniveau: HBO' staat als vast veld in de vacature.
    assert outcome.profile.education_level == "hbo"
    # Het model gaf geen eisen: die van de regels blijven staan.
    assert len(outcome.profile.requirements) == 6
    assert (outcome.ai_generated, outcome.profile.alternative_titles) == (True, ["Toezichthouder"])


async def test_alternative_titles_are_only_checked_on_their_form() -> None:
    ollama = FakeOllama(
        _answer(
            jobTitle="Inspecteur natuur",
            alternativeTitles=[
                "Nature inspector",
                "nature inspector",
                "Inspecteur natuur",
                "x",
                "123 inspecteur",
                "https://kwaadaardig.example/klik",
                "een hele lange titel met veel te veel woorden erin",
                "Toezichthouder natuur",
            ],
        )
    )

    outcome = await _refine(ollama, INSPECTOR)

    assert outcome.profile.alternative_titles == ["Nature inspector", "Toezichthouder natuur"]


async def test_answer_that_adds_nothing_keeps_the_rules_without_an_ai_label() -> None:
    ollama = FakeOllama(_answer(jobTitle="Inspecteur natuur", keywords=["BOA"]))
    rules = analyze_text(INSPECTOR)

    outcome = await _refine(ollama, INSPECTOR)

    assert (outcome.profile, outcome.ai_generated, outcome.model_version, outcome.message) == (
        rules,
        False,
        None,
        NOTHING_USABLE,
    )


# ---------- als het mislukt ----------


@pytest.mark.parametrize(
    ("ollama", "reason"),
    [
        (FakeOllama(status=500), "Taalmodel: Het taalmodel gaf een fout (HTTP 500)."),
        (FakeOllama("geen json"), "Taalmodel: Het taalmodel gaf geen geldig antwoord."),
        (
            FakeOllama({"jobTitle": "Inspecteur"}),
            "Taalmodel: Het antwoord van het taalmodel had niet de afgesproken vorm.",
        ),
        (
            FakeOllama(_answer(jobTitle="Inspecteur", requirements=[_requirement("x", kind="verzonnen-soort")])),
            "Taalmodel: Het antwoord van het taalmodel had niet de afgesproken vorm.",
        ),
        (
            FakeOllama(error=httpx2.ConnectError("geweigerd")),
            "Taalmodel: Kan het taalmodel niet bereiken. Draait Ollama?",
        ),
        (
            FakeOllama(error=httpx2.ReadTimeout("te laat")),
            "Taalmodel: Het taalmodel gaf geen antwoord binnen 3 minuten.",
        ),
    ],
)
async def test_failure_keeps_the_rules_and_tells_the_admin_why(
    ollama: FakeOllama, reason: str, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    error_log = FakeErrorLog()

    outcome = await _refine(ollama, INSPECTOR, error_log)

    # De recruiter krijgt het voorstel van de regels met een korte melding; de reden staat in het foutenlog.
    assert (outcome.profile, outcome.ai_generated, outcome.model_version, outcome.message) == (
        analyze_text(INSPECTOR),
        False,
        None,
        FALLBACK,
    )
    assert error_log.records == [("ai.failed", reason)]
    failed = next(r for r in caplog.records if getattr(r, "fields", {}).get("event") == "ai.vacancy_profile")
    assert failed.fields["outcome"] == "failed"


async def test_logs_have_no_text_of_the_vacancy_or_the_answer(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    ollama = FakeOllama(
        _answer(
            jobTitle="Inspecteur natuur",
            alternativeTitles=["Nature inspector"],
            requirements=[_requirement("Je hebt een hbo-opleiding Bos- en natuurbeheer.", "education")],
        )
    )

    await _refine(ollama, INSPECTOR)

    lines = [JsonFormatter().format(record) for record in caplog.records]
    entry = next(json.loads(line) for line in lines if '"ai.vacancy_profile"' in line)
    assert {key: entry[key] for key in ("model", "promptVersion", "outcome", "promptTokens", "outputTokens")} == {
        "model": TEST_MODEL,
        "promptVersion": PROMPT_VERSION,
        "outcome": "used",
        "promptTokens": 321,
        "outputTokens": 123,
    }
    for forbidden in ("Inspecteur", "inspector", "hbo-opleiding", "natuurbeheer", "Provincie"):
        assert not any(forbidden in line for line in lines), forbidden
