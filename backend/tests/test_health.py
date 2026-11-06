"""GET /health."""

import pytest
from fastapi.testclient import TestClient

from app import __version__
from app.main import create_app


def test_health_is_down_when_database_is_unreachable(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "down", "version": __version__, "checks": {"database": "down"}}


@pytest.mark.db
def test_health_is_ok_with_database(make_settings, database_url: str) -> None:
    with TestClient(create_app(make_settings(database_url=database_url))) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": __version__, "checks": {"database": "ok"}}
