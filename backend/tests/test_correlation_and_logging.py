"""correlationId per verzoek, en logregels zonder persoonsgegevens (AGENTS.md §3)."""

import json
import logging
import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.logging import JsonFormatter


def _request_logs(caplog: pytest.LogCaptureFixture) -> list[dict]:
    records = [r for r in caplog.records if getattr(r, "fields", {}).get("event") == "http.request"]
    return [json.loads(JsonFormatter().format(record)) for record in records]


def test_new_correlation_id_when_none_is_sent(client: TestClient) -> None:
    response = client.get("/api/v1/searches")

    uuid.UUID(response.headers["x-correlation-id"])


def test_valid_incoming_correlation_id_is_reused(client: TestClient) -> None:
    response = client.get("/api/v1/bestaat-niet", headers={"X-Correlation-ID": "frontend-1234"})

    assert response.headers["x-correlation-id"] == "frontend-1234"
    assert response.json()["correlationId"] == "frontend-1234"


@pytest.mark.parametrize("unsafe", ["kort", "<script>alert(1)</script>", "a" * 65])
def test_unsafe_incoming_correlation_id_is_replaced(client: TestClient, unsafe: str) -> None:
    response = client.get("/api/v1/searches", headers={"X-Correlation-ID": unsafe})

    uuid.UUID(response.headers["x-correlation-id"])


def test_request_log_has_route_but_no_query_string(
    recruiter_client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)

    response = recruiter_client.get("/api/v1/search-methods", params={"naam": "Testpersoon Verzonnen"})

    [line] = _request_logs(caplog)
    assert line["event"] == "http.request"
    assert line["method"] == "GET"
    assert line["route"] == "/api/v1/search-methods"
    assert line["status"] == 200
    assert isinstance(line["durationMs"], float)
    assert line["correlationId"] == response.headers["x-correlation-id"]
    assert "Verzonnen" not in json.dumps(line)
    # Ook de HTTP-client logt de URL met querystring niet.
    assert "Verzonnen" not in caplog.text


def test_health_requests_are_only_logged_at_debug(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)

    client.get("/health")

    assert _request_logs(caplog) == []
