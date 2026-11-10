"""CSRF: een POST, PUT, PATCH of DELETE van een andere herkomst wordt geweigerd (featurekaart scherm 1)."""

from fastapi.testclient import TestClient

from app.core.csrf import BLOCKED_TITLE
from app.main import create_app

FOREIGN = "https://kwaadwillend.example"


def test_post_from_another_origin_is_refused(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login", json={"email": "x@example.org", "password": "x"}, headers={"Origin": FOREIGN}
    )

    assert response.status_code == 403
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["title"] == BLOCKED_TITLE
    assert response.json()["correlationId"] == response.headers["x-correlation-id"]


def test_post_from_the_app_itself_passes(client: TestClient) -> None:
    # Lege body: de controle laat het verzoek door en de gewone invoercontrole geeft 422.
    response = client.post("/api/v1/auth/login", json={}, headers={"Origin": "http://localhost:3000"})

    assert response.status_code == 422


def test_cross_site_request_without_origin_is_refused(client: TestClient) -> None:
    response = client.post("/api/v1/auth/logout", headers={"Sec-Fetch-Site": "cross-site"})

    assert response.status_code == 403


def test_get_is_never_blocked_by_the_origin_check(client: TestClient) -> None:
    # Lezen verandert niets; zonder sessie volgt gewoon 401.
    assert client.get("/api/v1/searches", headers={"Origin": FOREIGN}).status_code == 401


def test_allowed_origins_come_from_the_settings(make_settings) -> None:
    app = create_app(make_settings(allowed_origins=["https://sourcing.example"]))

    with TestClient(app) as client:
        allowed = client.post("/api/v1/auth/login", json={}, headers={"Origin": "https://sourcing.example/"})
        refused = client.post("/api/v1/auth/login", json={}, headers={"Origin": "http://localhost:3000"})

    assert (allowed.status_code, refused.status_code) == (422, 403)
