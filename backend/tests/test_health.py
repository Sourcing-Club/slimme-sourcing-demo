"""GET /health."""

import httpx2
import pytest
from fastapi.testclient import TestClient

from app import __version__
from app.api.deps import current_user
from app.main import create_app
from tests.helpers import OPENWEBUI_API_KEY, OPENWEBUI_URL, TEST_MODEL, FakeOpenWebUI, fake_user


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


@pytest.mark.parametrize(("models", "state"), [([TEST_MODEL], "up"), (["ander-model:1b"], "down")])
def test_system_health_shows_the_ai_model_when_it_is_on(make_settings, models: list[str], state: str) -> None:
    server = FakeOpenWebUI()
    server.models = models
    settings = make_settings(
        ai_enabled=True,
        openwebui_url=OPENWEBUI_URL,
        openwebui_api_key=OPENWEBUI_API_KEY,
        openwebui_model=TEST_MODEL,
    )
    app = create_app(settings, transport=httpx2.MockTransport(server))
    app.dependency_overrides[current_user] = lambda: fake_user("admin")
    with TestClient(app) as client:
        checks = client.get("/api/v1/health").json()["checks"]

    # Zonder taalmodel staat er geen check 'ai-model' (zie de test hierboven); met taalmodel wel.
    assert checks[-1] == {"id": "ai-model", "name": "AI-model (Open WebUI)", "state": state}
