"""POST en GET /api/v1/vacancies/analyses: tekst, bestand of link naar een zoekprofiel met eisen en zoektermen
(scherm 3). Het taalmodel is een nep-Open WebUI; werkenvoornederland.nl een nep-pagina."""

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

from app.ai.vacancy import PROMPT_VERSION, AiOutcome
from app.api.deps import current_user
from app.api.v1.vacancies import AI_OFF, GONE, ONE_OF_THREE
from app.core.logging import JsonFormatter
from app.main import create_app
from app.schemas.vacancies import VacancyProfile
from app.services.vacancy_analyses import UNEXPECTED, VacancyAnalyses
from tests.helpers import (
    OPENWEBUI_API_KEY,
    OPENWEBUI_URL,
    TEST_MODEL,
    FakeErrorLog,
    FakeOpenWebUI,
    FakeTime,
    fake_user,
    make_docx,
    make_pdf,
)

ANALYSES = "/api/v1/vacancies/analyses"
FIXTURES = Path(__file__).parent / "fixtures" / "vacatures"
VACANCY = (FIXTURES / "inspecteur_natuur.txt").read_text(encoding="utf-8")
PAGE = (FIXTURES / "werkenvoornederland.html").read_text(encoding="utf-8")
PAGE_URL = "https://www.werkenvoornederland.nl/vacatures/directiesecretaris-NVWA-2026-5774"
PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

# Wat de nep-Open WebUI als antwoord van het model geeft.
MODEL_ANSWER = {
    "vacancyTitle": "Inspecteur natuur (36 uur)",
    "searchTerms": ["Inspecteur natuur", "Toezichthouder natuur", "Nature inspector"],
    "searchTermsEnglish": [],
    "requirements": [
        {"label": "Je hebt een hbo-opleiding Bos- en natuurbeheer.", "kind": "education", "mustHave": True},
        {"label": "Je hebt rijbewijs B.", "kind": "certification", "mustHave": True},
    ],
    "educationLevel": "hbo",
}


class FakeNetwork:
    """Nep-Open WebUI plus een nep-werkenvoornederland.nl."""

    def __init__(self, server: FakeOpenWebUI, page_status: int = 200) -> None:
        self.server = server
        self.page_status = page_status
        self.page_requests: list[httpx2.Request] = []

    async def __call__(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.host == "www.werkenvoornederland.nl":
            self.page_requests.append(request)
            return httpx2.Response(self.page_status, text=PAGE if self.page_status == 200 else "")
        return await self.server(request)


def _wait(client: TestClient) -> None:
    """Wacht tot alle analyses op de achtergrond klaar zijn."""
    client.portal.call(client.app.state.vacancy_analyses.wait)


@contextmanager
def _ai_client(make_settings, network: FakeNetwork | FakeOpenWebUI, **overrides) -> Iterator[TestClient]:
    """Ingelogd als recruiter, met het taalmodel aan. Elk verzoek naar buiten gaat naar het nep-netwerk."""
    values = {
        "ai_enabled": True,
        "openwebui_url": OPENWEBUI_URL,
        "openwebui_api_key": OPENWEBUI_API_KEY,
        "openwebui_model": TEST_MODEL,
        **overrides,
    }
    app = create_app(make_settings(**values), transport=httpx2.MockTransport(network))
    app.dependency_overrides[current_user] = lambda: fake_user("recruiter")
    with TestClient(app) as client:
        yield client


def _analyze(client: TestClient, **kwargs) -> dict:
    """Start een analyse, wacht tot hij klaar is en geeft het eindresultaat."""
    started = client.post(ANALYSES, **kwargs)
    assert started.status_code == 202, started.text
    _wait(client)
    done = client.get(f"{ANALYSES}/{started.json()['id']}")
    assert done.status_code == 200
    return done.json()


# ---------- zonder taalmodel ----------


def test_analysis_needs_a_login(client: TestClient) -> None:
    assert client.post(ANALYSES, data={"vacancyText": VACANCY}).status_code == 401
    assert client.get(f"{ANALYSES}/{uuid.uuid4()}").status_code == 401


def test_without_ai_there_is_no_analysis(recruiter_client: TestClient) -> None:
    response = recruiter_client.post(ANALYSES, data={"vacancyText": VACANCY})

    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["detail"] == AI_OFF


def test_model_that_is_on_but_not_configured_gives_503(make_settings) -> None:
    server = FakeOpenWebUI(MODEL_ANSWER)
    with _ai_client(make_settings, server, openwebui_model=None) as client:
        response = client.post(ANALYSES, data={"vacancyText": VACANCY})

    assert response.status_code == 503
    assert server.requests == []


# ---------- met taalmodel ----------


def test_analysis_runs_in_the_background_and_gives_requirements_and_search_terms(make_settings) -> None:
    server = FakeOpenWebUI(MODEL_ANSWER)
    server.release = asyncio.Event()
    with _ai_client(make_settings, server) as client:
        started = client.post(ANALYSES, data={"vacancyText": VACANCY})
        analysis_id = started.json()["id"]
        running = client.get(f"{ANALYSES}/{analysis_id}")

        client.portal.call(server.release.set)
        _wait(client)
        done = client.get(f"{ANALYSES}/{analysis_id}")

    assert started.status_code == 202
    assert started.json() == {
        "id": analysis_id,
        "status": "running",
        "profile": None,
        "modelVersion": None,
        "message": None,
    }
    assert (running.status_code, running.json()["status"]) == (202, "running")
    assert done.status_code == 200
    assert done.json() == {
        "id": analysis_id,
        "status": "done",
        "profile": MODEL_ANSWER,
        "modelVersion": f"{TEST_MODEL} · {PROMPT_VERSION}",
        "message": None,
    }
    # De hele vacature ging naar het model.
    [body] = server.chat_bodies()
    assert "Je hebt een hbo-opleiding Bos- en natuurbeheer." in body["messages"][1]["content"]


@pytest.mark.parametrize(("data", "asked"), [({}, False), ({"region": "nl"}, False), ({"region": "eu"}, True)])
def test_region_decides_if_english_terms_are_asked(make_settings, data: dict[str, str], asked: bool) -> None:
    server = FakeOpenWebUI({**MODEL_ANSWER, "searchTermsEnglish": ["Wildlife officer"] if asked else []})
    with _ai_client(make_settings, server) as client:
        analysis = _analyze(client, data={"vacancyText": VACANCY, **data})

    [body] = server.chat_bodies()
    assert ("searchTermsEnglish" in body["response_format"]["json_schema"]["schema"]["properties"]) is asked
    assert analysis["profile"]["searchTermsEnglish"] == (["Wildlife officer"] if asked else [])


def test_unknown_region_is_refused(make_settings) -> None:
    server = FakeOpenWebUI(MODEL_ANSWER)
    with _ai_client(make_settings, server) as client:
        response = client.post(ANALYSES, data={"vacancyText": VACANCY, "region": "world"})

    assert response.status_code == 422
    assert server.requests == []


@pytest.mark.parametrize(
    ("filename", "content", "content_type"),
    [
        ("vacature.docx", make_docx(VACANCY.splitlines()), DOCX),
        ("vacature.pdf", make_pdf([VACANCY.splitlines()]), PDF),
    ],
)
def test_file_goes_to_the_model_too(make_settings, filename: str, content: bytes, content_type: str) -> None:
    server = FakeOpenWebUI(MODEL_ANSWER)
    with _ai_client(make_settings, server) as client:
        analysis = _analyze(client, files={"vacancyFile": (filename, content, content_type)})

    assert (analysis["status"], analysis["profile"]) == ("done", MODEL_ANSWER)
    [body] = server.chat_bodies()
    assert "Bos- en natuurbeheer" in body["messages"][1]["content"]


def test_link_to_werken_voor_nederland_is_fetched_and_goes_to_the_model(make_settings) -> None:
    network = FakeNetwork(FakeOpenWebUI(MODEL_ANSWER))
    with _ai_client(make_settings, network) as client:
        analysis = _analyze(client, data={"vacancyUrl": PAGE_URL})

    assert analysis["status"] == "done"
    assert [str(request.url) for request in network.page_requests] == [PAGE_URL]
    [body] = network.server.chat_bodies()
    user = body["messages"][1]["content"]
    assert "Dit vragen wij\nWO werk- en denkniveau." in user
    assert "Colofon" not in user and "Cookies op" not in user


@pytest.mark.parametrize(
    ("url", "page_status", "status", "reason"),
    [
        ("https://werkenbij.example/vacatures/1", 200, 422, "geen vacature op werkenvoornederland.nl"),
        ("https://www.werkenvoornederland.nl/organisaties/nvwa", 200, 422, "geen vacature op werkenvoornederland.nl"),
        (PAGE_URL, 404, 422, "niet gevonden"),
        (PAGE_URL, 500, 502, "fout van de site"),
    ],
)
def test_wrong_link_gets_a_dutch_message(make_settings, url: str, page_status: int, status: int, reason: str) -> None:
    network = FakeNetwork(FakeOpenWebUI(MODEL_ANSWER), page_status=page_status)
    with _ai_client(make_settings, network) as client:
        response = client.post(ANALYSES, data={"vacancyUrl": url})

    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["invalidParams"] == [{"name": "vacancyUrl", "reason": reason}]
    assert network.server.chat_bodies() == []


@pytest.mark.parametrize(
    ("data", "files", "status", "detail"),
    [
        ({}, None, 422, ONE_OF_THREE),
        ({"vacancyText": VACANCY, "vacancyUrl": PAGE_URL}, None, 422, ONE_OF_THREE),
        ({}, {"vacancyFile": ("foto.png", b"\x89PNG\r\n\x1a\n0000", "image/png")}, 415, None),
        ({}, {"vacancyFile": ("vacature.pdf", b"%PDF-1.7 kapot", PDF)}, 422, None),
        ({"vacancyText": "(36 uur)"}, None, 422, "Er staat te weinig tekst in de vacature om te analyseren."),
    ],
)
def test_wrong_input_gets_a_dutch_message(
    make_settings, data: dict, files: dict | None, status: int, detail: str | None
) -> None:
    with _ai_client(make_settings, FakeOpenWebUI(MODEL_ANSWER)) as client:
        response = client.post(ANALYSES, data=data, files=files)

    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["detail"]
    if detail:
        assert response.json()["detail"] == detail


def test_wrong_file_type_names_the_field(make_settings) -> None:
    with _ai_client(make_settings, FakeOpenWebUI(MODEL_ANSWER)) as client:
        response = client.post(ANALYSES, files={"vacancyFile": ("vacature.doc", b"\xd0\xcf\x11\xe0" + b"0" * 64)})

    assert response.json()["title"] == "Dit soort bestand kan de server niet lezen"
    assert response.json()["invalidParams"] == [{"name": "vacancyFile", "reason": "geen pdf of docx"}]


def test_failing_model_gives_a_failed_analysis_and_tells_the_admin(make_settings) -> None:
    error_log = FakeErrorLog()
    with _ai_client(make_settings, FakeOpenWebUI(status=500)) as client:
        client.app.state.error_log = error_log
        analysis = _analyze(client, data={"vacancyText": VACANCY})

    assert (analysis["status"], analysis["profile"], analysis["message"]) == (
        "failed",
        None,
        "Het taalmodel gaf een fout (HTTP 500).",
    )
    assert error_log.records == [("ai.failed", "Taalmodel: Het taalmodel gaf een fout (HTTP 500).")]


def test_answer_without_requirements_gives_a_failed_analysis(make_settings) -> None:
    with _ai_client(make_settings, FakeOpenWebUI({**MODEL_ANSWER, "requirements": []})) as client:
        analysis = _analyze(client, data={"vacancyText": VACANCY})

    assert (analysis["status"], analysis["message"]) == ("failed", "Het taalmodel vond geen eisen in de vacature.")


def test_someone_else_cannot_read_the_analysis(make_settings) -> None:
    with _ai_client(make_settings, FakeOpenWebUI(MODEL_ANSWER)) as client:
        analysis_id = client.post(ANALYSES, data={"vacancyText": VACANCY}).json()["id"]
        _wait(client)
        client.app.dependency_overrides[current_user] = lambda: fake_user("admin")
        other = client.get(f"{ANALYSES}/{analysis_id}")

    assert other.status_code == 404


def test_unknown_analysis_is_not_found(make_settings) -> None:
    with _ai_client(make_settings, FakeOpenWebUI(MODEL_ANSWER)) as client:
        response = client.get(f"{ANALYSES}/{uuid.uuid4()}")

    assert (response.status_code, response.json()["detail"]) == (404, GONE)


def test_at_most_two_analyses_with_the_model_at_the_same_time(make_settings) -> None:
    server = FakeOpenWebUI(MODEL_ANSWER)
    server.release = asyncio.Event()
    with _ai_client(make_settings, server) as client:
        answers = [client.post(ANALYSES, data={"vacancyText": VACANCY}) for _ in range(3)]
        client.portal.call(server.release.set)
        _wait(client)

    assert [answer.status_code for answer in answers] == [202, 202, 429]
    assert answers[2].json()["title"] == "Er lopen al twee analyses. Wacht tot er één klaar is."
    assert answers[2].headers["retry-after"] == "30"


def test_vacancy_text_is_not_logged(make_settings, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    with _ai_client(make_settings, FakeOpenWebUI(MODEL_ANSWER)) as client:
        _analyze(client, files={"vacancyFile": ("vacature.docx", make_docx(VACANCY.splitlines()), DOCX)})

    lines = [JsonFormatter().format(record) for record in caplog.records]
    read = [json.loads(line) for line in lines if '"vacancy.read"' in line]
    assert [entry["input"] for entry in read] == ["docx"]
    for forbidden in ("Inspecteur", "Contactpersoon", "06-12345678", "hbo-opleiding"):
        assert not any(forbidden in line for line in lines), forbidden


# ---------- bewaren in het geheugen ----------


def _outcome() -> AiOutcome:
    profile = VacancyProfile.model_validate({**MODEL_ANSWER})
    return AiOutcome(profile=profile, model_version="nep")


@pytest.mark.anyio
async def test_analysis_is_forgotten_a_quarter_of_an_hour_after_it_is_done() -> None:
    time = FakeTime()
    analyses = VacancyAnalyses(clock=time.clock)
    user_id = uuid.uuid4()

    async def work() -> AiOutcome:
        return _outcome()

    analysis = analyses.create(user_id, work)
    await analyses.wait()

    assert analyses.get(analysis.id, user_id) is analysis
    assert analysis.status == "done"
    assert analyses.get(analysis.id, uuid.uuid4()) is None
    time.now += 15 * 60
    assert analyses.get(analysis.id, user_id) is None


@pytest.mark.anyio
async def test_unexpected_error_gives_a_failed_analysis_without_its_text() -> None:
    analyses = VacancyAnalyses()

    async def work() -> AiOutcome:
        raise RuntimeError("geheim")

    analysis = analyses.create(uuid.uuid4(), work)
    await analyses.wait()

    assert (analysis.status, analysis.message) == ("failed", UNEXPECTED)
