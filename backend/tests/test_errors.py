"""Fouten als application/problem+json met correlationId (AGENTS.md §5)."""

import json
import logging
from collections.abc import Iterator

import httpx2
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import Field

from app.core.errors import PROBLEM_MEDIA_TYPE, AppError
from app.core.logging import JsonFormatter
from app.schemas.base import ApiModel

# Verzonnen naam. Hij mag nooit in een antwoord of logregel terechtkomen.
FICTIONAL_NAME = "Testpersoon Verzonnen"


class _ExampleBody(ApiModel):
    email: str = Field(min_length=5)
    max_results: int


@pytest.fixture
def test_client(app: FastAPI) -> Iterator[TestClient]:
    """Voegt routes toe die alleen in deze tests bestaan."""

    @app.post("/api/v1/test/validate")
    async def validate(body: _ExampleBody) -> dict[str, str]:
        return {}

    @app.get("/api/v1/test/conflict")
    async def conflict() -> None:
        raise AppError(409, detail="Iemand anders heeft deze kandidaat net beoordeeld.")

    @app.get("/api/v1/test/crash")
    async def crash() -> None:
        raise RuntimeError(f"Fout bij het profiel van {FICTIONAL_NAME}")

    with TestClient(app) as client:
        yield client


def _assert_problem(response: httpx2.Response, status: int, title: str) -> dict:
    assert response.status_code == status
    assert response.headers["content-type"].startswith(PROBLEM_MEDIA_TYPE)
    body = response.json()
    assert body["type"] == "about:blank"
    assert body["title"] == title
    assert body["status"] == status
    assert body["correlationId"] == response.headers["x-correlation-id"]
    return body


def test_unknown_route_gives_problem_json(test_client: TestClient) -> None:
    _assert_problem(test_client.get("/api/v1/bestaat-niet"), 404, "Niet gevonden")


def test_wrong_method_gives_problem_json_and_keeps_allow_header(test_client: TestClient) -> None:
    response = test_client.post("/health")

    _assert_problem(response, 405, "Deze actie kan hier niet")
    assert "GET" in response.headers["allow"]


def test_invalid_input_names_fields_without_echoing_values(test_client: TestClient) -> None:
    response = test_client.post("/api/v1/test/validate", json={"email": "a@b"})

    body = _assert_problem(response, 422, "De gegevens kloppen niet")
    assert body["invalidParams"] == [
        {"name": "email", "reason": "te kort"},
        {"name": "maxResults", "reason": "verplicht"},
    ]
    assert body["detail"] == "Controleer: email, maxResults."
    assert "a@b" not in response.text


def test_invalid_json_gives_problem_json(test_client: TestClient) -> None:
    response = test_client.post(
        "/api/v1/test/validate", content=b"{geen json", headers={"Content-Type": "application/json"}
    )

    body = _assert_problem(response, 422, "De gegevens kloppen niet")
    assert body["invalidParams"] == [{"name": "verzoek", "reason": "geen geldige JSON"}]


def test_app_error_keeps_dutch_title_and_detail(test_client: TestClient) -> None:
    body = _assert_problem(test_client.get("/api/v1/test/conflict"), 409, "Dit is al door iemand anders aangepast")

    assert body["detail"] == "Iemand anders heeft deze kandidaat net beoordeeld."


def test_unexpected_error_hides_details_and_logs_without_message(
    test_client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)

    response = test_client.get("/api/v1/test/crash")

    body = _assert_problem(response, 500, "Er ging iets mis op de server")
    assert FICTIONAL_NAME not in response.text
    errors = [r for r in caplog.records if getattr(r, "fields", {}).get("event") == "http.unhandled_error"]
    assert len(errors) == 1
    line = json.loads(JsonFormatter().format(errors[0]))
    assert line["errorType"] == "RuntimeError"
    assert line["route"] == "/api/v1/test/crash"
    assert line["correlationId"] == body["correlationId"]
    assert line["stack"]
    assert FICTIONAL_NAME not in json.dumps(line)


class _FakeErrorLog:
    def __init__(self) -> None:
        self.records: list[tuple[str, str]] = []

    async def record(self, event: str, message: str, *, source_id: str | None = None) -> None:
        self.records.append((event, message))


def test_unexpected_error_goes_to_the_error_log_with_route_but_without_its_text(test_client: TestClient) -> None:
    error_log = _FakeErrorLog()
    test_client.app.state.error_log = error_log

    assert test_client.get("/api/v1/test/crash").status_code == 500

    # Voor scherm 8: de route en het soort fout, nooit de tekst (daar stond een naam in).
    assert error_log.records == [
        ("http.unhandled_error", "Onverwachte fout bij GET /api/v1/test/crash (RuntimeError).")
    ]


def test_expected_errors_do_not_go_to_the_error_log(test_client: TestClient) -> None:
    error_log = _FakeErrorLog()
    test_client.app.state.error_log = error_log

    test_client.get("/api/v1/test/conflict")
    test_client.get("/api/v1/bestaat-niet")

    assert error_log.records == []
