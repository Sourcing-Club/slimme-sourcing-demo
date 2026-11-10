"""Inloggen (#156) tegen een echte PostgreSQL: sessiecookie, /me, uitloggen, rollen en de rem op pogingen."""

import hashlib
import json
import logging
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, insert, select, update

from app.core.logging import JsonFormatter
from app.core.security import SESSION_COOKIE, hash_password
from app.db import models
from app.main import create_app

pytestmark = pytest.mark.db

# Alleen verzonnen accounts (dezelfde als de nep-backend van de frontend).
PASSWORD = "test-wachtwoord"
RECRUITER = "recruiter@example.org"
ADMIN = "beheerder@example.org"
INVALID_LOGIN = "E-mailadres of wachtwoord klopt niet"


@pytest.fixture
def db_url(migrated_database_url: str) -> str:
    engine = create_engine(migrated_database_url)
    with engine.begin() as connection:
        for email, role in ((RECRUITER, "recruiter"), (ADMIN, "admin")):
            connection.execute(
                insert(models.User).values(email=email, password_hash=hash_password(PASSWORD), role=role)
            )
    engine.dispose()
    return migrated_database_url


def _client(make_settings, db_url: str, **overrides) -> TestClient:
    # https, want de sessiecookie is Secure en gaat anders niet mee terug.
    return TestClient(create_app(make_settings(database_url=db_url, **overrides)), base_url="https://testserver")


@pytest.fixture
def client(make_settings, db_url: str) -> Iterator[TestClient]:
    with _client(make_settings, db_url) as test_client:
        yield test_client


def _login(client: TestClient, email: str = RECRUITER, password: str = PASSWORD):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def _sql(db_url: str, statement) -> list:
    engine = create_engine(db_url)
    with engine.begin() as connection:
        result = connection.execute(statement)
        rows = result.all() if result.returns_rows else []
    engine.dispose()
    return rows


# ---------- inloggen ----------


def test_login_returns_the_user_and_sets_a_safe_session_cookie(client: TestClient) -> None:
    response = _login(client)

    assert response.status_code == 200
    body = response.json()
    assert body == {"id": body["id"], "email": RECRUITER, "role": "recruiter"}
    cookie = response.headers["set-cookie"].lower()
    for part in ("httponly", "secure", "samesite=lax", "path=/", "max-age=28800"):
        assert part in cookie


def test_password_and_session_token_are_only_stored_as_hashes(client: TestClient, db_url: str) -> None:
    token = _login(client).cookies[SESSION_COOKIE]

    [(password_hash,)] = _sql(db_url, select(models.User.password_hash).where(models.User.email == RECRUITER))
    session_hashes = [row[0] for row in _sql(db_url, select(models.UserSession.token_hash))]
    assert password_hash.startswith("$argon2id$")
    assert PASSWORD not in password_hash
    assert session_hashes == [hashlib.sha256(token.encode()).hexdigest()]


def test_wrong_password_and_unknown_email_get_exactly_the_same_answer(client: TestClient) -> None:
    wrong = _login(client, password="fout-wachtwoord")
    unknown = _login(client, email="onbekend@example.org")

    for response in (wrong, unknown):
        assert response.status_code == 401
        assert response.headers["content-type"].startswith("application/problem+json")
        assert response.json()["title"] == INVALID_LOGIN
        assert "set-cookie" not in response.headers
    without_id = [{k: v for k, v in r.json().items() if k != "correlationId"} for r in (wrong, unknown)]
    assert without_id[0] == without_id[1]


def test_email_is_not_case_sensitive(client: TestClient) -> None:
    assert _login(client, email="  Recruiter@Example.ORG ").status_code == 200


def test_login_only_accepts_json(client: TestClient) -> None:
    response = client.post("/api/v1/auth/login", data={"email": RECRUITER, "password": PASSWORD})

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")


# ---------- sessie ----------


def test_me_needs_a_session_and_then_returns_the_user(client: TestClient) -> None:
    without = client.get("/api/v1/auth/me")
    assert (without.status_code, without.json()["title"]) == (401, "Je bent niet (meer) ingelogd")

    _login(client, email=ADMIN)
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 200
    assert (response.json()["email"], response.json()["role"]) == (ADMIN, "admin")


def test_logout_ends_the_session_also_for_the_old_token(client: TestClient) -> None:
    token = _login(client).cookies[SESSION_COOKIE]

    response = client.post("/api/v1/auth/logout")

    assert response.status_code == 204
    assert "max-age=0" in response.headers["set-cookie"].lower()
    assert client.get("/api/v1/auth/me").status_code == 401
    # Ook wie het oude token nog heeft, komt er niet meer in.
    client.cookies.set(SESSION_COOKIE, token, domain="testserver")
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.post("/api/v1/auth/logout").status_code == 401


def test_expired_session_gives_401(client: TestClient, db_url: str) -> None:
    _login(client)
    _sql(db_url, update(models.UserSession).values(expires_at=datetime.now(UTC) - timedelta(minutes=1)))

    assert client.get("/api/v1/auth/me").status_code == 401


def test_disabled_account_cannot_log_in_and_loses_its_session(client: TestClient, db_url: str) -> None:
    _login(client)
    _sql(db_url, update(models.User).where(models.User.email == RECRUITER).values(is_active=False))

    assert client.get("/api/v1/auth/me").status_code == 401
    response = _login(client)
    assert (response.status_code, response.json()["title"]) == (401, INVALID_LOGIN)


# ---------- rollen ----------


def test_admin_part_is_only_for_the_admin(client: TestClient) -> None:
    _login(client)
    assert client.get("/api/v1/health").status_code == 403

    _login(client, email=ADMIN)
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["checks"][1] == {"id": "database", "name": "Database", "state": "up"}


def test_logged_in_user_can_use_the_protected_endpoints(client: TestClient) -> None:
    _login(client)

    assert client.get("/api/v1/searches").json() == []
    assert client.get("/api/v1/search-methods").status_code == 200


# ---------- rem op pogingen ----------


def test_too_many_failed_attempts_give_429_also_with_the_right_password(make_settings, db_url: str) -> None:
    with _client(make_settings, db_url, login_max_attempts=3) as client:
        for _ in range(3):
            assert _login(client, password="fout-wachtwoord").status_code == 401

        response = _login(client)
        other_account = _login(client, email=ADMIN)

    assert response.status_code == 429
    assert response.json()["title"] == "Te veel inlogpogingen. Probeer het over 15 minuten opnieuw."
    assert 0 < int(response.headers["retry-after"]) <= 15 * 60
    # Een ander account vanaf hetzelfde adres kan nog wel inloggen (per IP-adres mag 4 keer zoveel).
    assert other_account.status_code == 200


# ---------- logs ----------


def test_login_logs_contain_no_email_or_password(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)

    _login(client, password="fout-wachtwoord")
    _login(client)

    lines = [JsonFormatter().format(record) for record in caplog.records]
    events = [json.loads(line).get("event") for line in lines]
    assert "auth.login_failed" in events
    assert "auth.login" in events
    assert not any(RECRUITER in line or PASSWORD in line or "fout-wachtwoord" in line for line in lines)
