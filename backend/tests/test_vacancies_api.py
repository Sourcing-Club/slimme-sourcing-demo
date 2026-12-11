"""POST en GET /api/v1/vacancies/analyses: tekst of een bestand naar een voorstel voor het zoekprofiel (scherm 3).

Zonder taalmodel is het voorstel er meteen. Met taalmodel (hier een nep-OpenAI) komt het betere voorstel later:
de frontend vraagt de status op (202 en pollen).
"""

import asyncio
import json
import logging
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import httpx2
import pytest
from fastapi.testclient import TestClient

from app.ai.vacancy import FALLBACK, PROMPT_VERSION
from app.api.deps import current_user
from app.api.v1.vacancies import GONE
from app.core.logging import JsonFormatter
from app.main import create_app
from app.services.vacancy import analyze_text
from app.services.vacancy_analyses import VacancyAnalyses
from tests.helpers import OPENAI_URL, TEST_KEY, TEST_MODEL, FakeOpenAI, FakeTime, fake_user, make_docx, make_pdf

ANALYSES = "/api/v1/vacancies/analyses"
VACANCY = (Path(__file__).parent / "fixtures" / "vacatures" / "inspecteur_natuur.txt").read_text(encoding="utf-8")
PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

# Wat de nep-OpenAI als antwoord van het model geeft.
MODEL_ANSWER = {
    "jobTitle": "Inspecteur natuur",
    "alternativeTitles": ["Toezichthouder natuur", "Nature inspector"],
    "requirements": [
        {"label": "Je hebt een hbo-opleiding Bos- en natuurbeheer.", "kind": "education", "mustHave": True},
        {"label": "Je hebt rijbewijs B.", "kind": "certification", "mustHave": True},
    ],
    "educationLevel": "hbo",
    "keywords": ["BOA"],
}


def _wait(client: TestClient) -> None:
    """Wacht tot alle analyses op de achtergrond klaar zijn."""
    client.portal.call(client.app.state.vacancy_analyses.wait)


@contextmanager
def _ai_client(make_settings, fake: FakeOpenAI, **overrides) -> Iterator[TestClient]:
    """Ingelogd als recruiter, met het taalmodel aan. Elk verzoek naar 'OpenAI' gaat naar de nep-OpenAI."""
    values = {
        "ai_enabled": True,
        "openai_base_url": OPENAI_URL,
        "openai_model": TEST_MODEL,
        "openai_api_key": TEST_KEY,
        **overrides,
    }
    app = create_app(make_settings(**values), transport=httpx2.MockTransport(fake))
    app.dependency_overrides[current_user] = lambda: fake_user("recruiter")
    with TestClient(app) as client:
        yield client


# ---------- zonder taalmodel ----------


def test_analysis_needs_a_login(client: TestClient) -> None:
    assert client.post(ANALYSES, data={"vacancyText": VACANCY}).status_code == 401
    assert client.get(f"{ANALYSES}/{uuid.uuid4()}").status_code == 401


def test_without_ai_the_proposal_of_the_rules_is_there_at_once(recruiter_client: TestClient) -> None:
    response = recruiter_client.post(ANALYSES, data={"vacancyText": VACANCY})

    assert response.status_code == 202
    analysis = response.json()
    assert (analysis["status"], analysis["aiGenerated"], analysis["modelVersion"], analysis["message"]) == (
        "done",
        False,
        None,
        None,
    )
    profile = analysis["profile"]
    assert (profile["jobTitle"], profile["educationLevel"], profile["keywords"]) == (
        "Inspecteur natuur",
        "hbo",
        ["BOA"],
    )
    assert profile["requirements"][0] == {
        "label": "Je hebt een hbo-opleiding Bos- en natuurbeheer.",
        "kind": "education",
        "mustHave": True,
    }
    # Ophalen geeft hetzelfde, nu met 200: de analyse is klaar.
    again = recruiter_client.get(f"{ANALYSES}/{analysis['id']}")
    assert (again.status_code, again.json()) == (200, analysis)


@pytest.mark.parametrize(
    ("filename", "content", "content_type"),
    [
        ("vacature.docx", make_docx(VACANCY.splitlines()), DOCX),
        ("vacature.pdf", make_pdf([VACANCY.splitlines()]), PDF),
    ],
)
def test_file_gives_the_same_proposal_as_the_text(
    recruiter_client: TestClient, filename: str, content: bytes, content_type: str
) -> None:
    from_text = recruiter_client.post(ANALYSES, data={"vacancyText": VACANCY}).json()

    response = recruiter_client.post(ANALYSES, files={"vacancyFile": (filename, content, content_type)})

    assert response.status_code == 202
    assert response.json()["profile"] == from_text["profile"]


@pytest.mark.parametrize(
    ("data", "files", "status", "invalid"),
    [
        ({}, None, 422, None),
        ({"vacancyText": VACANCY, "vacancyUrl": "https://werkenbij.example/1"}, None, 422, None),
        (
            {"vacancyUrl": "https://werkenbij.example/1"},
            None,
            422,
            {"name": "vacancyUrl", "reason": "nog niet mogelijk"},
        ),
        ({}, {"vacancyFile": ("foto.png", b"\x89PNG\r\n\x1a\n0000", "image/png")}, 415, None),
        ({}, {"vacancyFile": ("vacature.pdf", b"%PDF-1.7 kapot", PDF)}, 422, None),
        ({"vacancyText": "(36 uur)"}, None, 422, None),
    ],
)
def test_wrong_input_gets_a_dutch_message(
    recruiter_client: TestClient, data: dict, files: dict | None, status: int, invalid: dict | None
) -> None:
    response = recruiter_client.post(ANALYSES, data=data, files=files)

    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["detail"]
    if invalid:
        assert invalid in response.json()["invalidParams"]


def test_wrong_file_type_names_the_field(recruiter_client: TestClient) -> None:
    response = recruiter_client.post(ANALYSES, files={"vacancyFile": ("vacature.doc", b"\xd0\xcf\x11\xe0" + b"0" * 64)})

    assert response.json()["title"] == "Dit soort bestand kan de server niet lezen"
    assert response.json()["invalidParams"] == [{"name": "vacancyFile", "reason": "geen pdf of docx"}]


def test_unknown_analysis_is_not_found(recruiter_client: TestClient) -> None:
    response = recruiter_client.get(f"{ANALYSES}/{uuid.uuid4()}")

    assert (response.status_code, response.json()["detail"]) == (404, GONE)


def test_vacancy_text_is_not_logged(recruiter_client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)

    recruiter_client.post(ANALYSES, files={"vacancyFile": ("vacature.docx", make_docx(VACANCY.splitlines()), DOCX)})

    lines = [JsonFormatter().format(record) for record in caplog.records]
    analyzed = [json.loads(line) for line in lines if '"vacancy.analyzed"' in line]
    assert [(entry["input"], entry["requirementCount"]) for entry in analyzed] == [("docx", 6)]
    for forbidden in ("Inspecteur", "Contactpersoon", "06-12345678", "hbo-opleiding"):
        assert not any(forbidden in line for line in lines), forbidden


# ---------- met taalmodel ----------


def test_with_ai_the_better_proposal_comes_later_with_an_ai_label(make_settings) -> None:
    fake = FakeOpenAI(MODEL_ANSWER)
    fake.release = asyncio.Event()
    with _ai_client(make_settings, fake) as client:
        started = client.post(ANALYSES, data={"vacancyText": VACANCY})
        analysis_id = started.json()["id"]
        running = client.get(f"{ANALYSES}/{analysis_id}")

        client.portal.call(fake.release.set)
        _wait(client)
        done = client.get(f"{ANALYSES}/{analysis_id}")

    # Meteen: het voorstel van de regels, terwijl het model nog bezig is.
    assert (started.status_code, started.json()["status"], started.json()["aiGenerated"]) == (202, "running", False)
    assert started.json()["profile"]["alternativeTitles"] == []
    assert (running.status_code, running.json()["status"]) == (202, "running")
    # Daarna: het voorstel met het model, met een AI-label.
    assert done.status_code == 200
    analysis = done.json()
    assert (analysis["status"], analysis["aiGenerated"], analysis["modelVersion"]) == (
        "done",
        True,
        f"{TEST_MODEL} · {PROMPT_VERSION}",
    )
    assert analysis["profile"]["alternativeTitles"] == ["Toezichthouder natuur", "Nature inspector"]
    assert [r["label"] for r in analysis["profile"]["requirements"]] == [
        "Je hebt een hbo-opleiding Bos- en natuurbeheer.",
        "Je hebt rijbewijs B.",
    ]


def test_someone_else_cannot_read_the_analysis(make_settings) -> None:
    with _ai_client(make_settings, FakeOpenAI(MODEL_ANSWER)) as client:
        analysis_id = client.post(ANALYSES, data={"vacancyText": VACANCY}).json()["id"]
        _wait(client)
        client.app.dependency_overrides[current_user] = lambda: fake_user("admin")
        other = client.get(f"{ANALYSES}/{analysis_id}")

    assert other.status_code == 404


def test_failing_model_gives_the_proposal_of_the_rules_with_a_message(make_settings) -> None:
    with _ai_client(make_settings, FakeOpenAI(status=500)) as client:
        analysis_id = client.post(ANALYSES, data={"vacancyText": VACANCY}).json()["id"]
        _wait(client)
        analysis = client.get(f"{ANALYSES}/{analysis_id}").json()

    assert (analysis["status"], analysis["aiGenerated"], analysis["message"]) == ("done", False, FALLBACK)
    assert analysis["profile"] == json.loads(analyze_text(VACANCY).model_dump_json())


def test_at_most_two_analyses_with_the_model_at_the_same_time(make_settings) -> None:
    fake = FakeOpenAI(MODEL_ANSWER)
    fake.release = asyncio.Event()
    with _ai_client(make_settings, fake) as client:
        answers = [client.post(ANALYSES, data={"vacancyText": VACANCY}) for _ in range(3)]
        client.portal.call(fake.release.set)
        _wait(client)

    assert [answer.status_code for answer in answers] == [202, 202, 429]
    assert answers[2].json()["title"] == "Er lopen al twee analyses. Wacht tot er één klaar is."
    assert answers[2].headers["retry-after"] == "30"


def test_model_that_is_on_but_not_configured_gives_the_rules(make_settings) -> None:
    fake = FakeOpenAI(MODEL_ANSWER)
    with _ai_client(make_settings, fake, openai_model=None) as client:
        analysis = client.post(ANALYSES, data={"vacancyText": VACANCY}).json()

    assert (analysis["status"], analysis["aiGenerated"]) == ("done", False)
    assert fake.requests == []


# ---------- bewaren in het geheugen ----------


def test_analysis_is_forgotten_after_a_quarter_of_an_hour() -> None:
    time = FakeTime()
    analyses = VacancyAnalyses(clock=time.clock)
    user_id = uuid.uuid4()
    analysis = analyses.create(user_id, analyze_text(VACANCY))

    assert analyses.get(analysis.id, user_id) is analysis
    assert analyses.get(analysis.id, uuid.uuid4()) is None
    time.now += 15 * 60
    assert analyses.get(analysis.id, user_id) is None
