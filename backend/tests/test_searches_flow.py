"""De hele flow tegen een echte PostgreSQL: zoekopdracht starten, status opvragen, kandidaten, besluiten, export en
beheer (scherm 8).

De bronnen praten met een nep-netwerk dat de verzonnen voorbeeldantwoorden uit tests/fixtures/ geeft, en de limiet
gebruikt nep-tijd. Er gaat dus niets naar internet.
"""

import asyncio
import copy
import csv
import io
import json
import logging
import re
import time
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, insert, select, update

from app.api.v1.vacancies import AI_OFF, ONE_OF_THREE
from app.core.logging import JsonFormatter
from app.core.security import hash_password
from app.db import models
from app.main import create_app
from app.services.candidates import iso_week, recent_weeks
from app.services.matching import MatchResult, RequirementMatch
from app.services.rate_limit import RateLimiters
from app.services.searches import ANALYSIS_FAILED, INTERRUPTED, PENDING_TITLE
from tests.helpers import (
    OPENWEBUI_API_KEY,
    OPENWEBUI_URL,
    TEST_MODEL,
    FakeOpenWebUI,
    FakeOrcid,
    FakeTime,
    fixture_json,
)

pytestmark = pytest.mark.db

PASSWORD = "test-wachtwoord"
RECRUITER = "recruiter@example.org"
OTHER = "ander@example.org"
ADMIN = "beheerder@example.org"
TITLE = "Inspecteur natuur (36 uur) - Provincie Voorbeeld"
FIXTURES = Path(__file__).parent / "fixtures" / "vacatures"
# De verzonnen vacature die de frontend meestuurt (vacancyText).
VACANCY = (FIXTURES / "inspecteur_natuur.txt").read_text(encoding="utf-8")
PAGE = (FIXTURES / "werkenvoornederland.html").read_text(encoding="utf-8")
PAGE_URL = "https://www.werkenvoornederland.nl/vacatures/directiesecretaris-NVWA-2026-5774"
# Het zoekprofiel dat het nep-taalmodel uit de vacature haalt.
PROFILE = {
    "vacancyTitle": TITLE,
    "searchTerms": ["Inspecteur natuur"],
    "searchTermsEnglish": [],
    "requirements": [
        {"label": "Je hebt een hbo-opleiding Bos- en natuurbeheer.", "kind": "education", "mustHave": True}
    ],
    "educationLevel": None,
}


class FakeNetwork:
    """Nep-internet: SearXNG geeft de voorbeeldpagina's, Exa het voorbeeldantwoord, Open WebUI het zoekprofiel en
    werkenvoornederland.nl een voorbeeldvacature."""

    def __init__(self) -> None:
        self.requests: list[httpx2.Request] = []
        self.searxng_down = False
        self.exa_answer = fixture_json("exa_search.json")
        # Als dit gezet is, wacht elk verzoek naar een bron tot de test het vrijgeeft (zo zie je 'running').
        self.release: asyncio.Event | None = None
        self._pages = {1: fixture_json("searxng_page1.json"), 2: fixture_json("searxng_page2.json")}
        self.orcid = FakeOrcid()
        self.ai = FakeOpenWebUI(PROFILE)

    async def __call__(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.host == "openwebui.test":
            return await self.ai(request)
        if request.url.host == "www.werkenvoornederland.nl":
            return httpx2.Response(200, text=PAGE)
        self.requests.append(request)
        if self.release is not None:
            await self.release.wait()
        if request.url.host == "searxng.test":
            if self.searxng_down:
                raise httpx2.ConnectError("verbinding geweigerd", request=request)
            page = int(request.url.params["pageno"])
            return httpx2.Response(200, json=self._pages.get(page, self._pages[2]))
        if request.url.host == "api.exa.ai":
            return httpx2.Response(200, json=self.exa_answer)
        if request.url.host in ("orcid.org", "pub.orcid.org"):
            return self.orcid(request)
        return httpx2.Response(404)


@pytest.fixture
def db_url(migrated_database_url: str) -> str:
    engine = create_engine(migrated_database_url)
    with engine.begin() as connection:
        for email, role in ((RECRUITER, "recruiter"), (OTHER, "recruiter"), (ADMIN, "admin")):
            connection.execute(
                insert(models.User).values(email=email, password_hash=hash_password(PASSWORD), role=role)
            )
    engine.dispose()
    return migrated_database_url


@pytest.fixture
def network() -> FakeNetwork:
    return FakeNetwork()


def _client(make_settings, db_url: str, network: FakeNetwork, login_as: str | None = RECRUITER, **overrides):
    values = {
        "database_url": db_url,
        "searxng_url": "http://searxng.test:8080",
        "cache_ttl_days": 0,
        # Het taalmodel staat aan; het is de nep-Open WebUI van FakeNetwork.
        "ai_enabled": True,
        "openwebui_url": OPENWEBUI_URL,
        "openwebui_api_key": OPENWEBUI_API_KEY,
        "openwebui_model": TEST_MODEL,
        **overrides,
    }
    settings = make_settings(**values)
    time = FakeTime()
    app = create_app(
        settings,
        transport=httpx2.MockTransport(network),
        rate_limiters=RateLimiters(clock=time.clock, sleep=time.sleep),
    )
    client = TestClient(app, base_url="https://testserver")
    client.__enter__()
    if login_as:
        assert client.post("/api/v1/auth/login", json={"email": login_as, "password": PASSWORD}).status_code == 200
    return client


@pytest.fixture
def client(make_settings, db_url: str, network: FakeNetwork) -> Iterator[TestClient]:
    test_client = _client(make_settings, db_url, network)
    yield test_client
    test_client.__exit__(None, None, None)


@pytest.fixture
def admin(make_settings, db_url: str, network: FakeNetwork) -> Iterator[TestClient]:
    """Ingelogd als beheerder (scherm 8)."""
    admin_client = _client(make_settings, db_url, network, login_as=ADMIN)
    yield admin_client
    admin_client.__exit__(None, None, None)


def _post(client: TestClient, methods: tuple[str, ...] = ("linkedin-xray",), region: str = "nl", **vacancy):
    """POST /searches zoals de frontend het stuurt. Zonder vacature-veld: de verzonnen vacaturetekst."""
    data = {"region": region, "methodIds": list(methods), **(vacancy or {"vacancyText": VACANCY})}
    return client.post("/api/v1/searches", data=data)


def _start(client: TestClient, methods: tuple[str, ...] = ("linkedin-xray",), region: str = "nl") -> str:
    response = _post(client, methods, region)
    assert response.status_code == 202, response.text
    return response.json()["id"]


def _wait(client: TestClient) -> None:
    """Wacht tot alle zoekopdrachten op de achtergrond klaar zijn."""
    client.portal.call(client.app.state.search_runtime.jobs.wait)


def _sql(db_url: str, statement) -> list:
    engine = create_engine(db_url)
    with engine.begin() as connection:
        result = connection.execute(statement)
        rows = result.all() if result.returns_rows else []
    engine.dispose()
    return rows


# ---------- starten, status en kandidaten ----------


def test_search_runs_in_the_background_and_gives_candidates(client: TestClient, network: FakeNetwork) -> None:
    search_id = _start(client)
    _wait(client)

    response = client.get(f"/api/v1/searches/{search_id}")
    assert response.status_code == 200
    search = response.json()
    assert (search["status"], search["region"], search["candidateCount"]) == ("done", "nl", 3)
    # Titel en profiel komen van het taalmodel; de vacaturetekst zelf bewaart de backend niet.
    assert search["vacancyTitle"] == TITLE
    assert search["criteria"] == PROFILE
    [question] = network.ai.chat_bodies()
    assert "Inspecteur natuur" in question["messages"][-1]["content"]
    assert search["sources"] == [
        {
            "methodId": "linkedin-xray",
            "name": "LinkedIn (via zoekmachine)",
            "status": "done",
            "candidateCount": 3,
            "message": "Zoekmachine Bing werkte niet (te veel verzoeken). Probeer het over een uur opnieuw.",
        }
    ]
    # De functietitel uit de vacature werd de zoekterm.
    query = network.requests[0].url.params["q"]
    assert query.startswith('"Inspecteur natuur" ') and query.endswith("site:nl.linkedin.com/in")

    [summary] = client.get("/api/v1/searches").json()
    assert summary["id"] == search_id
    created, expires = (datetime.fromisoformat(summary[k]) for k in ("createdAt", "expiresAt"))
    assert expires - created == timedelta(days=30)

    candidates = client.get(f"/api/v1/searches/{search_id}/candidates").json()
    assert [c["name"] for c in candidates] == ["Testpersoon Een", "Voorbeeld Twee", "Fictief Drie"]
    first = candidates[0]
    assert (first["headline"], first["country"], first["location"], first["decision"]) == (
        "Inspecteur natuur bij Provincie Voorbeeld",
        "Nederland",
        "Utrecht",
        "open",
    )
    # De matching staat standaard uit: geen score, groep, uitleg, eisen of mailvoorstel.
    assert search["matchStatus"] == "off"
    assert (
        first["score"],
        first["matchGroup"],
        first["explanation"],
        first["summary"],
        first["requirements"],
        first["mailDraft"],
    ) == (None, None, None, None, [], None)
    assert [(s["methodId"], s["label"], s["url"]) for s in first["sources"]] == [
        ("linkedin-xray", "LinkedIn-profiel", "https://nl.linkedin.com/in/fictief-testprofiel-1")
    ]
    assert client.get(f"/api/v1/candidates/{first['id']}").json() == first


def test_search_has_a_temporary_title_while_the_vacancy_is_analyzed(client: TestClient, network: FakeNetwork) -> None:
    network.ai.release = asyncio.Event()
    search_id = _start(client)

    running = client.get(f"/api/v1/searches/{search_id}")
    assert running.status_code == 202
    body = running.json()
    assert (body["status"], body["vacancyTitle"], body["criteria"]) == ("running", PENDING_TITLE, None)
    assert body["sources"][0]["status"] == "running"
    assert client.get("/api/v1/searches").json()[0]["vacancyTitle"] == PENDING_TITLE

    client.portal.call(network.ai.release.set)
    _wait(client)
    done = client.get(f"/api/v1/searches/{search_id}").json()
    assert (done["status"], done["vacancyTitle"]) == ("done", TITLE)


def test_vacancy_link_is_read_analyzed_and_searched(client: TestClient, network: FakeNetwork) -> None:
    response = _post(client, region="eu", vacancyUrl=PAGE_URL)
    assert response.status_code == 202, response.text
    _wait(client)

    search = client.get(f"/api/v1/searches/{response.json()['id']}").json()
    assert (search["status"], search["region"], search["vacancyTitle"]) == ("done", "eu", TITLE)
    # De tekst van de pagina ging naar het taalmodel, niet de link.
    [question] = network.ai.chat_bodies()
    assert PAGE_URL not in question["messages"][-1]["content"]


def test_eu_search_asks_for_english_terms_and_searches_on_them(client: TestClient, network: FakeNetwork) -> None:
    network.ai.answer = {**PROFILE, "searchTermsEnglish": ["Nature inspector"]}

    search_id = _start(client, region="eu")
    _wait(client)

    [question] = network.ai.chat_bodies()
    assert "searchTermsEnglish" in question["response_format"]["json_schema"]["schema"]["properties"]
    assert client.get(f"/api/v1/searches/{search_id}").json()["criteria"]["searchTermsEnglish"] == ["Nature inspector"]
    xray_query = next(r for r in network.requests if r.url.host == "searxng.test").url.params["q"]
    assert xray_query.startswith('("Inspecteur natuur" OR "Nature inspector") ')


def test_without_ai_no_search_is_started(make_settings, db_url: str, network: FakeNetwork) -> None:
    client = _client(make_settings, db_url, network, ai_enabled=False)
    try:
        response = _post(client)
        listed = client.get("/api/v1/searches").json()
    finally:
        client.__exit__(None, None, None)

    assert response.status_code == 503
    assert response.json()["detail"] == AI_OFF
    assert listed == []
    assert network.requests == []


def test_search_fails_with_a_message_when_the_analysis_fails(
    client: TestClient, admin: TestClient, network: FakeNetwork
) -> None:
    network.ai.status = 500
    search_id = _start(client)
    _wait(client)

    search = client.get(f"/api/v1/searches/{search_id}").json()
    assert (search["status"], search["vacancyTitle"], search["criteria"]) == ("failed", PENDING_TITLE, None)
    [source] = search["sources"]
    assert source["status"] == "failed"
    assert source["message"].startswith(ANALYSIS_FAILED)
    # De bronnen zijn niet gevraagd.
    assert network.requests == []
    [error] = admin.get("/api/v1/admin/errors").json()
    assert error["message"].startswith("Taalmodel: ")


def test_search_fails_when_the_model_finds_no_search_terms(client: TestClient, network: FakeNetwork) -> None:
    network.ai.answer = {**PROFILE, "searchTerms": ["x"]}
    search_id = _start(client)
    _wait(client)

    search = client.get(f"/api/v1/searches/{search_id}").json()
    assert search["status"] == "failed"
    assert "geen functietitel" in search["sources"][0]["message"]
    assert network.requests == []


def test_running_search_answers_202_until_it_is_done(client: TestClient, network: FakeNetwork) -> None:
    network.release = asyncio.Event()
    search_id = _start(client)

    running = client.get(f"/api/v1/searches/{search_id}")
    assert running.status_code == 202
    assert (running.json()["status"], running.json()["sources"][0]["status"]) == ("running", "running")
    assert client.get("/api/v1/searches").json()[0]["status"] == "running"

    client.portal.call(network.release.set)
    _wait(client)
    assert client.get(f"/api/v1/searches/{search_id}").status_code == 200


def test_failing_source_keeps_the_results_of_the_other(make_settings, db_url: str, network: FakeNetwork) -> None:
    network.searxng_down = True
    client = _client(make_settings, db_url, network, enabled_sources=["linkedin-xray", "exa"], exa_key="nep-sleutel")
    try:
        search_id = _start(client, ("linkedin-xray", "exa"))
        _wait(client)
        search = client.get(f"/api/v1/searches/{search_id}").json()
        candidates = client.get(f"/api/v1/searches/{search_id}/candidates").json()
    finally:
        client.__exit__(None, None, None)

    assert search["status"] == "done"
    assert search["sources"] == [
        {
            "methodId": "linkedin-xray",
            "name": "LinkedIn (via zoekmachine)",
            "status": "failed",
            "candidateCount": 0,
            "message": "Kan SearXNG niet bereiken. Draait de container?",
        },
        {"methodId": "exa", "name": "Exa (zoeken in gewone taal)", "status": "done", "candidateCount": 3},
    ]
    assert len(candidates) == 3
    exa_request = next(r for r in network.requests if r.url.host == "api.exa.ai")
    assert json.loads(exa_request.content)["query"] == "Inspecteur natuur die werkt in Nederland"


# Een profiel met meer zoektermen en een niveau.
RICH_PROFILE = {
    "vacancyTitle": TITLE,
    "searchTerms": ["Inspecteur natuur", "Toezichthouder natuur", "Nature inspector"],
    "searchTermsEnglish": [],
    "requirements": [
        {"label": "Je hebt een hbo-opleiding Bos- en natuurbeheer.", "kind": "education", "mustHave": True},
        {"label": "Ervaring met dierenwelzijn is een pré.", "kind": "experience", "mustHave": False},
    ],
    "educationLevel": "hbo",
}


def test_each_source_searches_on_the_search_terms_of_the_model(
    make_settings, db_url: str, network: FakeNetwork
) -> None:
    network.ai.answer = RICH_PROFILE
    client = _client(make_settings, db_url, network, enabled_sources=["linkedin-xray", "exa"], exa_key="nep-sleutel")
    try:
        search_id = _start(client, ("linkedin-xray", "exa"))
        _wait(client)
        search = client.get(f"/api/v1/searches/{search_id}").json()
    finally:
        client.__exit__(None, None, None)

    # Het zoekprofiel staat bij de zoekopdracht: de recruiter ziet waarop is gezocht.
    assert search["criteria"] == RICH_PROFILE
    assert search["vacancyTitle"] == TITLE
    # X-ray zoekt op alle zoektermen (OF); Exa op de beste twee, met het niveau.
    xray_query = next(r for r in network.requests if r.url.host == "searxng.test").url.params["q"]
    assert xray_query.startswith('("Inspecteur natuur" OR "Toezichthouder natuur" OR "Nature inspector") ')
    exa_request = next(r for r in network.requests if r.url.host == "api.exa.ai")
    assert json.loads(exa_request.content)["query"] == (
        "Inspecteur natuur of Toezichthouder natuur die werkt in Nederland, met hbo-niveau"
    )


def test_profile_of_the_model_is_cleaned_before_it_is_stored(
    client: TestClient, db_url: str, network: FakeNetwork
) -> None:
    network.ai.answer = {
        **RICH_PROFILE,
        "searchTerms": ["Inspecteur  natuur", "Toezichthouder natuur", "inspecteur natuur"],
        "requirements": [
            {"label": "Rijbewijs  B", "kind": "certification", "mustHave": True},
            {"label": "rijbewijs b", "kind": "certification", "mustHave": True},
        ],
    }

    search_id = _start(client)
    _wait(client)

    [(criteria,)] = _sql(db_url, select(models.Search.criteria).where(models.Search.id == uuid.UUID(search_id)))
    assert criteria["searchTerms"] == ["Inspecteur natuur", "Toezichthouder natuur"]
    assert [r["label"] for r in criteria["requirements"]] == ["Rijbewijs B"]


def test_search_of_before_the_search_terms_is_still_shown(client: TestClient, db_url: str) -> None:
    search_id = _start(client)
    _wait(client)
    # Zo bewaarde een zoekopdracht het profiel vóór de zoektermen.
    old = {"vacancyTitle": TITLE, "jobTitle": "Inspecteur natuur", "alternativeTitles": ["Boswachter"], "keywords": []}
    _sql(db_url, update(models.Search).where(models.Search.id == uuid.UUID(search_id)).values(criteria=old))

    search = client.get(f"/api/v1/searches/{search_id}").json()

    assert search["criteria"]["searchTerms"] == ["Inspecteur natuur", "Boswachter"]


def test_search_fails_when_every_source_fails(client: TestClient, network: FakeNetwork) -> None:
    network.searxng_down = True
    search_id = _start(client)
    _wait(client)

    search = client.get(f"/api/v1/searches/{search_id}").json()

    assert (search["status"], search["candidateCount"], search["sources"][0]["status"]) == ("failed", 0, "failed")
    assert client.get(f"/api/v1/searches/{search_id}/candidates").json() == []


def test_same_person_from_two_sources_becomes_one_candidate(make_settings, db_url: str, network: FakeNetwork) -> None:
    # Exa vindt het eerste X-ray-profiel ook (andere schrijfwijze van de link).
    network.exa_answer = copy.deepcopy(network.exa_answer)
    network.exa_answer["results"][0]["url"] = "https://www.linkedin.com/in/Fictief-Testprofiel-1?trk=exa"
    client = _client(make_settings, db_url, network, enabled_sources=["linkedin-xray", "exa"], exa_key="nep-sleutel")
    try:
        search_id = _start(client, ("linkedin-xray", "exa"))
        _wait(client)
        candidates = client.get(f"/api/v1/searches/{search_id}/candidates").json()
    finally:
        client.__exit__(None, None, None)

    # 3 van X-ray + 4 van Exa (het dubbele Exa-profiel is door de nieuwe link geen dubbel meer), 1 persoon gedeeld.
    assert len(candidates) == 6
    merged = candidates[0]
    assert [s["methodId"] for s in merged["sources"]] == ["linkedin-xray", "exa"]
    assert merged["name"] == "Testpersoon Een"
    assert merged["details"]["Opleiding"] == "Bachelor Bos- en natuurbeheer, Fictieve Hogeschool"


# ---------- invoer en toegang ----------


@pytest.mark.parametrize(
    "vacancy",
    [
        {"vacancyText": ""},
        {"vacancyText": VACANCY, "vacancyUrl": PAGE_URL},
    ],
    ids=["geen vacature", "tekst en link"],
)
def test_exactly_one_vacancy_field_is_needed(client: TestClient, network: FakeNetwork, vacancy: dict) -> None:
    response = _post(client, **vacancy)

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["detail"] == ONE_OF_THREE
    assert client.get("/api/v1/searches").json() == []
    assert network.ai.chat_bodies() == []


def test_link_outside_werkenvoornederland_is_refused_at_the_field(client: TestClient) -> None:
    response = _post(client, vacancyUrl="https://example.org/vacature")

    assert response.status_code == 422
    assert [param["name"] for param in response.json()["invalidParams"]] == ["vacancyUrl"]
    assert client.get("/api/v1/searches").json() == []


def test_unknown_method_is_refused_with_a_dutch_message(client: TestClient) -> None:
    response = _post(client, ("bestaat-niet",))

    assert response.status_code == 422
    assert "Onbekende zoekmethode" in response.json()["detail"]
    assert {"name": "methodIds", "reason": "onbekende zoekmethode"} in response.json()["invalidParams"]
    assert client.get("/api/v1/searches").json() == []


@pytest.mark.parametrize(
    ("data", "param"),
    [
        ({"vacancyText": VACANCY, "region": "nl"}, {"name": "methodIds", "reason": "verplicht"}),
        (
            {"vacancyText": VACANCY, "region": "us", "methodIds": ["linkedin-xray"]},
            {"name": "region", "reason": "geen geldige keuze"},
        ),
    ],
)
def test_missing_or_invalid_fields_are_named(client: TestClient, data: dict, param: dict) -> None:
    response = client.post("/api/v1/searches", data=data)

    assert response.status_code == 422
    assert param in response.json()["invalidParams"]


def test_method_that_is_on_but_not_configured_is_refused(make_settings, db_url: str, network: FakeNetwork) -> None:
    client = _client(make_settings, db_url, network, enabled_sources=["linkedin-xray", "exa"])
    try:
        response = client.post("/api/v1/searches", data={"vacancyText": VACANCY, "region": "nl", "methodIds": ["exa"]})
    finally:
        client.__exit__(None, None, None)

    assert response.status_code == 422
    assert response.json()["invalidParams"] == [{"name": "methodIds", "reason": "zoekmethode nu niet beschikbaar"}]


def test_a_user_can_start_a_limited_number_of_searches_per_hour(
    make_settings, db_url: str, network: FakeNetwork
) -> None:
    client = _client(make_settings, db_url, network, searches_per_hour=2)
    other = _client(make_settings, db_url, network, login_as=OTHER, searches_per_hour=2)
    try:
        _start(client)
        _start(client)
        refused = client.post(
            "/api/v1/searches", data={"vacancyText": VACANCY, "region": "nl", "methodIds": ["linkedin-xray"]}
        )
        # Een andere gebruiker heeft een eigen grens.
        _start(other)
        _wait(client)
        _wait(other)
        listed = client.get("/api/v1/searches").json()
    finally:
        client.__exit__(None, None, None)
        other.__exit__(None, None, None)

    assert refused.status_code == 429
    assert refused.json()["title"].startswith("Te veel zoekopdrachten. Probeer het over ")
    assert refused.json()["detail"] == "Je kunt max. 2 zoekopdrachten per uur starten."
    assert 60 <= int(refused.headers["retry-after"]) <= 3600
    assert len(listed) == 2


def test_searches_need_login(make_settings, db_url: str, network: FakeNetwork) -> None:
    client = _client(make_settings, db_url, network, login_as=None)
    try:
        started = client.post(
            "/api/v1/searches", data={"vacancyText": VACANCY, "region": "nl", "methodIds": ["linkedin-xray"]}
        )
        listed = client.get("/api/v1/searches")
    finally:
        client.__exit__(None, None, None)

    assert (started.status_code, listed.status_code) == (401, 401)


def test_someone_else_cannot_see_or_change_your_search(
    client: TestClient, make_settings, db_url: str, network: FakeNetwork
) -> None:
    search_id = _start(client)
    _wait(client)
    candidate_id = client.get(f"/api/v1/searches/{search_id}/candidates").json()[0]["id"]

    other = _client(make_settings, db_url, network, login_as=OTHER)
    try:
        answers = [
            other.get(f"/api/v1/searches/{search_id}").status_code,
            other.get(f"/api/v1/searches/{search_id}/candidates").status_code,
            other.get(f"/api/v1/candidates/{candidate_id}").status_code,
            other.patch(f"/api/v1/candidates/{candidate_id}", json={"decision": "approved"}).status_code,
        ]
        listed = other.get("/api/v1/searches").json()
    finally:
        other.__exit__(None, None, None)

    assert answers == [404, 404, 404, 404]
    assert listed == []
    assert client.get(f"/api/v1/candidates/{candidate_id}").json()["decision"] == "open"


# ---------- besluiten ----------


def _stats(db_url: str) -> list[tuple[str, int, int]]:
    rows = _sql(
        db_url, select(models.DecisionStat.week, models.DecisionStat.reviewed_count, models.DecisionStat.approved_count)
    )
    return [tuple(row) for row in rows]


def test_decisions_are_saved_counted_once_and_rejected_candidates_are_deleted(client: TestClient, db_url: str) -> None:
    search_id = _start(client)
    _wait(client)
    first, second, third = (c["id"] for c in client.get(f"/api/v1/searches/{search_id}/candidates").json())
    week = iso_week(datetime.now(UTC))

    approved = client.patch(f"/api/v1/candidates/{first}", json={"decision": "approved"})
    again = client.patch(f"/api/v1/candidates/{first}", json={"decision": "approved"})
    assert (approved.status_code, approved.json()["decision"], again.json()["decision"]) == (
        200,
        "approved",
        "approved",
    )
    assert _stats(db_url) == [(week, 1, 1)]

    rejected = client.patch(f"/api/v1/candidates/{second}", json={"decision": "rejected"})
    assert (rejected.status_code, rejected.json()["decision"]) == (200, "rejected")
    assert client.get(f"/api/v1/candidates/{second}").status_code == 404
    assert [c["id"] for c in client.get(f"/api/v1/searches/{search_id}/candidates").json()] == [first, third]
    assert client.get(f"/api/v1/searches/{search_id}").json()["candidateCount"] == 2
    assert _sql(db_url, select(models.Candidate.id).where(models.Candidate.id == uuid.UUID(second))) == []
    assert _stats(db_url) == [(week, 2, 1)]

    mail = client.patch(f"/api/v1/candidates/{third}", json={"mailDraft": "Beste kandidaat, (verzonnen tekst)"})
    assert (mail.json()["mailDraft"], mail.json()["mailDraftEditedByUser"], mail.json()["decision"]) == (
        "Beste kandidaat, (verzonnen tekst)",
        True,
        "open",
    )
    assert _stats(db_url) == [(week, 2, 1)]
    assert client.patch(f"/api/v1/candidates/{third}", json={}).status_code == 422


def test_decisions_at_the_same_time_are_counted_once_and_counted_down_correctly(
    client: TestClient, db_url: str
) -> None:
    search_id = _start(client)
    _wait(client)
    first, second, third = (c["id"] for c in client.get(f"/api/v1/searches/{search_id}/candidates").json())

    async def at_the_same_time(*changes: tuple[str, str]) -> list[int]:
        # Twee verzoeken tegelijk in dezelfde app, zoals twee tabbladen die op hetzelfde moment klikken.
        transport = httpx2.ASGITransport(app=client.app)
        async with httpx2.AsyncClient(
            transport=transport, base_url="https://testserver", cookies=client.cookies
        ) as http:
            answers = await asyncio.gather(
                *(http.patch(f"/api/v1/candidates/{cid}", json={"decision": decision}) for cid, decision in changes)
            )
        return [answer.status_code for answer in answers]

    assert client.portal.call(at_the_same_time, (first, "approved"), (first, "approved")) == [200, 200]
    assert client.portal.call(at_the_same_time, (second, "rejected"), (third, "rejected")) == [200, 200]

    assert _stats(db_url) == [(iso_week(datetime.now(UTC)), 3, 1)]
    assert client.get(f"/api/v1/searches/{search_id}").json()["candidateCount"] == 1


# ---------- logs en herstart ----------


def test_logs_contain_no_vacancy_or_candidate_data(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)

    search_id = _start(client)
    _wait(client)
    first = client.get(f"/api/v1/searches/{search_id}/candidates").json()[0]["id"]
    client.patch(f"/api/v1/candidates/{first}", json={"decision": "rejected"})

    lines = [JsonFormatter().format(record) for record in caplog.records]
    events = {json.loads(line).get("event") for line in lines}
    assert {
        "search.started",
        "ai.vacancy_profile",
        "search.profile_ready",
        "source.search",
        "search.finished",
        "candidate.decided",
    } <= events
    for forbidden in ("Provincie Voorbeeld", "Testpersoon", "fictief-testprofiel", "Inspecteur natuur", "Bos- en"):
        assert not any(forbidden in line for line in lines), forbidden


def test_search_that_was_running_during_a_restart_is_failed(make_settings, db_url: str, network: FakeNetwork) -> None:
    [(user_id,)] = _sql(db_url, select(models.User.id).where(models.User.email == RECRUITER))
    search_id = uuid.uuid4()
    now = datetime.now(UTC)
    _sql(
        db_url,
        insert(models.Search).values(
            id=search_id,
            user_id=user_id,
            vacancy_title="Verzonnen vacature",
            region="nl",
            status="running",
            candidate_count=0,
            created_at=now,
            expires_at=now + timedelta(days=30),
        ),
    )
    _sql(db_url, insert(models.SearchSource).values(search_id=search_id, source_id="linkedin-xray", status="running"))

    client = _client(make_settings, db_url, network)  # opstarten = onderbroken zoekopdrachten nakijken
    try:
        search = client.get(f"/api/v1/searches/{search_id}").json()
    finally:
        client.__exit__(None, None, None)

    assert search["status"] == "failed"
    assert search["sources"][0] == {
        "methodId": "linkedin-xray",
        "name": "LinkedIn (via zoekmachine)",
        "status": "failed",
        "candidateCount": 0,
        "message": INTERRUPTED,
    }


# ---------- export (scherm 7) ----------


def _approve(client: TestClient, search_id: str, *positions: int) -> list[str]:
    candidates = client.get(f"/api/v1/searches/{search_id}/candidates").json()
    ids = [candidates[position]["id"] for position in positions]
    for candidate_id in ids:
        assert client.patch(f"/api/v1/candidates/{candidate_id}", json={"decision": "approved"}).status_code == 200
    return ids


def test_export_has_only_the_approved_candidates_and_is_logged(client: TestClient, admin: TestClient) -> None:
    search_id = _start(client)
    _wait(client)
    approved = _approve(client, search_id, 0, 2)

    response = client.get(f"/api/v1/searches/{search_id}/export")

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    export = response.json()
    assert (export["searchId"], export["vacancyTitle"]) == (search_id, TITLE)
    assert [candidate["id"] for candidate in export["candidates"]] == approved
    first = export["candidates"][0]
    # Precies de velden van ExportCandidate in de frontend: geen profieltekst, details of mailtekst.
    assert set(first) == {
        "id",
        "name",
        "headline",
        "country",
        "score",
        "explanation",
        "requirements",
        "sources",
        "decision",
    }
    assert (first["name"], first["decision"], first["score"], first["requirements"]) == (
        "Testpersoon Een",
        "approved",
        None,
        [],
    )

    [entry] = admin.get("/api/v1/admin/exports").json()
    assert datetime.fromisoformat(entry["exportedAt"]) == datetime.fromisoformat(export["generatedAt"])
    assert {key: entry[key] for key in ("userEmail", "searchId", "vacancyTitle", "candidateCount", "format")} == {
        "userEmail": RECRUITER,
        "searchId": search_id,
        "vacancyTitle": TITLE,
        "candidateCount": 2,
        "format": "json",
    }


def test_csv_export_opens_well_in_excel_and_is_logged(client: TestClient, admin: TestClient) -> None:
    search_id = _start(client)
    _wait(client)
    _approve(client, search_id, 1)

    response = client.get(f"/api/v1/searches/{search_id}/export.csv")

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert response.headers["cache-control"] == "no-store"
    assert re.fullmatch(
        r'attachment; filename="kandidaten-inspecteur-natuur-36-uur-provincie-\d{4}-\d{2}-\d{2}\.csv"',
        response.headers["content-disposition"],
    )
    assert response.content.startswith(b"\xef\xbb\xbf")
    header, row = csv.reader(io.StringIO(response.content.decode("utf-8-sig")), delimiter=";")
    values = dict(zip(header, row, strict=True))
    assert (values["naam"], values["bronnen"]) == ("Voorbeeld Twee", "LinkedIn (via zoekmachine)")
    assert values["profiel"].startswith("https://nl.linkedin.com/in/")
    assert values["zoekopdrachten"].startswith('"Inspecteur natuur" ')

    [entry] = admin.get("/api/v1/admin/exports").json()
    assert (entry["format"], entry["candidateCount"]) == ("csv", 1)


def test_export_of_a_running_or_someone_elses_search_is_refused(
    client: TestClient, admin: TestClient, network: FakeNetwork
) -> None:
    network.release = asyncio.Event()
    search_id = _start(client)

    running = client.get(f"/api/v1/searches/{search_id}/export")
    assert running.status_code == 409
    assert running.json()["title"] == "De zoekopdracht loopt nog"
    client.portal.call(network.release.set)
    _wait(client)

    # Ook de beheerder kan de kandidaten van een ander niet exporteren.
    assert [admin.get(f"/api/v1/searches/{search_id}/{path}").status_code for path in ("export", "export.csv")] == [
        404,
        404,
    ]
    assert admin.get("/api/v1/admin/exports").json() == []


# ---------- beheer (scherm 8) ----------


def test_failing_source_is_in_the_error_log_with_the_correlation_id(
    client: TestClient, admin: TestClient, network: FakeNetwork
) -> None:
    network.searxng_down = True
    started = client.post(
        "/api/v1/searches", data={"vacancyText": VACANCY, "region": "nl", "methodIds": ["linkedin-xray"]}
    )
    _wait(client)

    [error] = admin.get("/api/v1/admin/errors").json()

    assert error["message"] == "LinkedIn (via zoekmachine): Kan SearXNG niet bereiken. Draait de container?"
    assert error["methodId"] == "linkedin-xray"
    # De zoekopdracht liep op de achtergrond, met het correlationId van het verzoek dat hem startte.
    assert error["correlationId"] == started.headers["x-correlation-id"]


def test_unexpected_error_is_in_the_error_log_without_its_text(client: TestClient, admin: TestClient) -> None:
    async def crash() -> None:
        raise RuntimeError("Fout bij het profiel van Testpersoon Een")

    client.app.add_api_route("/api/v1/test/crash", crash)
    response = client.get("/api/v1/test/crash")

    assert response.status_code == 500
    [error] = admin.get("/api/v1/admin/errors").json()
    assert error["message"] == "Onverwachte fout bij GET /api/v1/test/crash (RuntimeError)."
    assert (error["correlationId"], error["methodId"]) == (response.headers["x-correlation-id"], None)


def test_model_quality_has_eight_weeks_with_the_decisions_of_this_week(client: TestClient, admin: TestClient) -> None:
    search_id = _start(client)
    _wait(client)
    first, second, _ = (c["id"] for c in client.get(f"/api/v1/searches/{search_id}/candidates").json())
    client.patch(f"/api/v1/candidates/{first}", json={"decision": "approved"})
    client.patch(f"/api/v1/candidates/{second}", json={"decision": "rejected"})

    weeks = admin.get("/api/v1/admin/model-quality").json()

    now = datetime.now(UTC)
    assert [week["week"] for week in weeks] == recent_weeks(now)
    assert weeks[-1] == {
        "week": iso_week(now),
        "reviewedCount": 2,
        "approvedCount": 1,
        "averageScore": None,
        "modelVersion": None,
    }
    assert [week["reviewedCount"] for week in weeks[:-1]] == [0] * 7


# ---------- matching ----------


class RecordingMatcher:
    """Onthoudt wat hij te beoordelen kreeg. Met `error` gooit hij die fout, zoals een kapot beslismodel."""

    model_version = "test-model"

    def __init__(self, error: Exception | None = None) -> None:
        self.calls: list[tuple] = []
        self.error = error

    async def match(self, vacancy, candidates):
        self.calls.append((vacancy, list(candidates)))
        if self.error is not None:
            raise self.error
        return []


def test_matcher_gets_the_stored_candidates_and_the_search_profile(client: TestClient, network: FakeNetwork) -> None:
    matcher = RecordingMatcher()
    client.app.state.search_runtime.matcher = matcher
    search_id = _start(client)
    _wait(client)

    [(vacancy, candidates)] = matcher.calls
    assert vacancy.vacancy_title == TITLE
    stored = client.get(f"/api/v1/searches/{search_id}/candidates").json()
    assert [str(candidate.candidate_id) for candidate in candidates] == [candidate["id"] for candidate in stored]
    first = candidates[0]
    assert (first.job_title, first.company, first.profile_text) == (
        "Inspecteur natuur",
        "Provincie Voorbeeld",
        stored[0]["profileText"],
    )


def test_orcid_candidates_keep_their_email_but_the_matcher_never_sees_it(
    make_settings, db_url: str, network: FakeNetwork
) -> None:
    client = _client(
        make_settings,
        db_url,
        network,
        enabled_sources=["orcid"],
        orcid_client_id="APP-NEPCLIENT",
        orcid_client_secret="nep-geheim",
    )
    matcher = RecordingMatcher()
    client.app.state.search_runtime.matcher = matcher
    try:
        search_id = _start(client, ("orcid",))
        _wait(client)
        stored = client.get(f"/api/v1/searches/{search_id}/candidates").json()
    finally:
        client.__exit__(None, None, None)

    # Regio NL: alleen de twee Nederlandse profielen uit de voorbeeldantwoorden.
    by_name = {candidate["name"]: candidate for candidate in stored}
    assert sorted(by_name) == ["Fictief Vier", "Testpersoon Een"]
    first = by_name["Testpersoon Een"]
    assert first["email"] == "testpersoon.een@example.org"
    assert first["country"] == "Nederland"
    assert first["details"]["Werkervaring"].startswith("2019-03 – heden: Senior onderzoeker")
    assert by_name["Fictief Vier"]["email"] == ""
    # Naar het taalmodel gaan alleen beroepsgegevens: nergens een e-mailadres.
    [(_vacancy, candidates)] = matcher.calls
    assert len(candidates) == 2
    assert "@" not in repr(candidates)


def test_matcher_is_not_asked_when_there_are_no_candidates(client: TestClient, network: FakeNetwork) -> None:
    matcher = RecordingMatcher()
    client.app.state.search_runtime.matcher = matcher
    network.searxng_down = True
    _start(client)
    _wait(client)

    assert matcher.calls == []


def test_search_stays_usable_when_the_matcher_fails(
    client: TestClient, admin: TestClient, network: FakeNetwork
) -> None:
    client.app.state.search_runtime.matcher = RecordingMatcher(error=RuntimeError("Fout bij Testpersoon Een"))
    search_id = _start(client)
    _wait(client)

    search = client.get(f"/api/v1/searches/{search_id}").json()
    assert (search["status"], search["matchStatus"], search["candidateCount"]) == ("done", "failed", 3)
    candidates = client.get(f"/api/v1/searches/{search_id}/candidates").json()
    assert [(candidate["score"], candidate["matchGroup"]) for candidate in candidates] == [(None, None)] * 3
    # Voor de beheerder: een eigen Nederlandse melding, zonder de tekst van de fout.
    [error] = admin.get("/api/v1/admin/errors").json()
    assert error["message"] == "Kandidaten beoordelen mislukt door een onverwachte fout (RuntimeError)."


class ScriptedMatcher:
    """Beoordeelt de n-de kandidaat met het n-de paar statussen: (harde eis, pluspunt). Met `release` wacht hij."""

    model_version = "test-model"

    def __init__(self, *script: tuple[str, str]) -> None:
        self.script = script
        self.release: asyncio.Event | None = None

    async def match(self, vacancy, candidates):
        if self.release is not None:
            await self.release.wait()
        return [
            MatchResult(
                candidate.candidate_id,
                [
                    RequirementMatch("Hbo-opleiding Bos- en natuurbeheer", True, hard, 0.9),
                    RequirementMatch("Rijbewijs B", False, nice, 0.8),
                ],
            )
            for candidate, (hard, nice) in zip(candidates, self.script, strict=True)
        ]


def test_assessed_candidates_come_in_groups_with_score_and_requirements(
    client: TestClient, db_url: str, network: FakeNetwork
) -> None:
    # De fixture geeft Testpersoon Een, Voorbeeld Twee en Fictief Drie, in die volgorde.
    client.app.state.search_runtime.matcher = ScriptedMatcher(
        ("unknown", "met"), ("met", "unknown"), ("not_met", "met")
    )
    search_id = _start(client)
    _wait(client)

    search = client.get(f"/api/v1/searches/{search_id}").json()
    assert (search["status"], search["matchStatus"]) == ("done", "done")
    assert _sql(db_url, select(models.Search.match_model)) == [("test-model",)]
    candidates = client.get(f"/api/v1/searches/{search_id}/candidates").json()
    assert [(c["name"], c["matchGroup"], c["score"]) for c in candidates] == [
        ("Voorbeeld Twee", "proposed", 100),
        ("Testpersoon Een", "little_info", 0),
        ("Fictief Drie", "fails_requirement", 0),
    ]
    assert [c["explanation"] for c in candidates] == [
        "1 van 1 harde eisen gehaald.",
        "0 van 1 harde eisen gehaald, 1 onbekend.",
        "0 van 1 harde eisen gehaald, 1 niet gehaald.",
    ]
    assert candidates[0]["requirements"] == [
        {
            "id": "eis-1",
            "label": "Hbo-opleiding Bos- en natuurbeheer",
            "mustHave": True,
            "status": "met",
            "explanation": "Volgens de beoordeling wel (90% zeker).",
            "sourceId": None,
        },
        {
            "id": "eis-2",
            "label": "Rijbewijs B",
            "mustHave": False,
            "status": "unknown",
            "explanation": "Niet te zeggen uit het profiel.",
            "sourceId": None,
        },
    ]
    assert client.get(f"/api/v1/candidates/{candidates[0]['id']}").json() == candidates[0]


def test_search_answers_202_while_the_candidates_are_assessed(client: TestClient, network: FakeNetwork) -> None:
    matcher = ScriptedMatcher(("met", "met"), ("met", "met"), ("met", "met"))
    matcher.release = asyncio.Event()
    client.app.state.search_runtime.matcher = matcher
    search_id = _start(client)

    for _ in range(500):  # wachten tot de bronnen klaar zijn en het beoordelen loopt
        response = client.get(f"/api/v1/searches/{search_id}")
        if response.json()["matchStatus"] == "running":
            break
        time.sleep(0.01)
    assert response.status_code == 202
    assert response.json()["status"] == "running"
    assert [source["status"] for source in response.json()["sources"]] == ["done"]

    client.portal.call(matcher.release.set)
    _wait(client)
    done = client.get(f"/api/v1/searches/{search_id}")
    assert (done.status_code, done.json()["status"], done.json()["matchStatus"]) == (200, "done", "done")


class SlowMatcher:
    model_version = "test-model"

    async def match(self, vacancy, candidates):
        await asyncio.sleep(30)
        return []


def test_too_slow_assessment_gives_candidates_without_assessment(
    make_settings, db_url: str, network: FakeNetwork, admin: TestClient
) -> None:
    client = _client(make_settings, db_url, network, matching_timeout_seconds=1)
    try:
        client.app.state.search_runtime.matcher = SlowMatcher()
        search_id = _start(client)
        _wait(client)

        search = client.get(f"/api/v1/searches/{search_id}").json()
        candidates = client.get(f"/api/v1/searches/{search_id}/candidates").json()
    finally:
        client.__exit__(None, None, None)

    assert (search["status"], search["matchStatus"], len(candidates)) == ("done", "failed", 3)
    assert all(candidate["score"] is None for candidate in candidates)
    [error] = admin.get("/api/v1/admin/errors").json()
    assert error["message"] == "Kandidaten beoordelen duurde te lang (meer dan 1 seconden)."


def test_search_that_was_only_assessing_during_a_restart_keeps_its_candidates(
    make_settings, db_url: str, network: FakeNetwork
) -> None:
    [(user_id,)] = _sql(db_url, select(models.User.id).where(models.User.email == RECRUITER))
    search_id = uuid.uuid4()
    now = datetime.now(UTC)
    _sql(
        db_url,
        insert(models.Search).values(
            id=search_id,
            user_id=user_id,
            vacancy_title="Verzonnen vacature",
            region="nl",
            status="running",
            match_status="running",
            candidate_count=1,
            created_at=now,
            expires_at=now + timedelta(days=30),
        ),
    )
    _sql(db_url, insert(models.SearchSource).values(search_id=search_id, source_id="linkedin-xray", status="done"))
    _sql(
        db_url,
        insert(models.Candidate).values(
            id=uuid.uuid4(),
            search_id=search_id,
            position=0,
            name="Fictief Persoon",
            job_title="Inspecteur natuur",
            company="Provincie Voorbeeld",
            location="Utrecht",
            country="Nederland",
            profile_text="Verzonnen profiel.",
            details={},
            decision="open",
            created_at=now,
            expires_at=now + timedelta(days=28),
        ),
    )

    client = _client(make_settings, db_url, network)  # opstarten = onderbroken zoekopdrachten nakijken
    try:
        search = client.get(f"/api/v1/searches/{search_id}").json()
        candidates = client.get(f"/api/v1/searches/{search_id}/candidates").json()
    finally:
        client.__exit__(None, None, None)

    assert (search["status"], search["matchStatus"], search["sources"][0]["status"]) == ("done", "failed", "done")
    assert [(candidate["name"], candidate["score"]) for candidate in candidates] == [("Fictief Persoon", None)]
