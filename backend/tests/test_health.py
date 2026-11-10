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


def test_system_health_needs_login(client: TestClient) -> None:
    assert client.get("/api/v1/health").status_code == 401


def test_system_health_is_only_for_the_admin(recruiter_client: TestClient) -> None:
    response = recruiter_client.get("/api/v1/health")

    assert response.status_code == 403
    assert response.json()["title"] == "Je hebt geen toegang tot deze gegevens"


def test_system_health_is_always_200_with_the_state_per_part(admin_client: TestClient) -> None:
    response = admin_client.get("/api/v1/health")

    # Altijd 200: de beheerder ziet zo wélk onderdeel stuk is (docs/backend-contract.md, endpoint 7).
    assert response.status_code == 200
    assert response.json() == {
        "checks": [
            {"id": "api", "name": "Backend / API", "state": "up"},
            {"id": "database", "name": "Database", "state": "down"},
        ]
    }
