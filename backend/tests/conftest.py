"""Gedeelde fixtures. Tests gebruiken alleen verzonnen gegevens en doen geen verzoeken naar buiten."""

import os
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.api.deps import current_user
from app.core.config import BACKEND_DIR, DB_DRIVER, Settings
from app.main import create_app
from tests.helpers import fake_user


def _make_settings(**overrides: Any) -> Settings:
    """Instellingen voor tests, los van een eventuele .env of omgevingsvariabelen op de eigen computer."""
    values: dict[str, Any] = {
        "database_url": None,
        "postgres_password": "alleen-voor-tests",
        # Poort 1 op de eigen computer: daar draait geen database, dus /health meldt 'down'.
        "postgres_host": "127.0.0.1",
        "postgres_port": 1,
        "searxng_url": None,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


@pytest.fixture
def anyio_backend() -> str:
    """Async tests (`@pytest.mark.anyio`) draaien op asyncio, net als de app."""
    return "asyncio"


@pytest.fixture
def make_settings() -> Callable[..., Settings]:
    return _make_settings


@pytest.fixture
def app() -> FastAPI:
    return create_app(_make_settings())


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    """Zonder ingelogde gebruiker."""
    with TestClient(app) as test_client:
        yield test_client


def _client_as(app: FastAPI, role: str) -> Iterator[TestClient]:
    # Zonder database: de ingelogde gebruiker is verzonnen. Het echte inloggen staat in test_auth.py.
    app.dependency_overrides[current_user] = lambda: fake_user(role)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def recruiter_client(app: FastAPI) -> Iterator[TestClient]:
    yield from _client_as(app, "recruiter")


@pytest.fixture
def admin_client(app: FastAPI) -> Iterator[TestClient]:
    yield from _client_as(app, "admin")


@pytest.fixture
def database_url() -> str:
    """URL van een echte test-PostgreSQL uit TEST_DATABASE_URL.

    Zonder die URL wordt de test overgeslagen, behalve als REQUIRE_DB_TESTS=1 (zo in CI): dan faalt hij.
    """
    url = os.environ.get("TEST_DATABASE_URL")
    if url:
        return url
    if os.environ.get("REQUIRE_DB_TESTS") == "1":
        pytest.fail("REQUIRE_DB_TESTS=1, maar TEST_DATABASE_URL ontbreekt")
    pytest.skip("Geen TEST_DATABASE_URL: databasetest overgeslagen (draait wel in CI)")


@pytest.fixture
def migrated_database_url(database_url: str) -> str:
    """De testdatabase op de nieuwste migratie, met lege tabellen."""
    url = make_url(database_url).set(drivername=DB_DRIVER)
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.attributes["database_url"] = url
    config.attributes["configure_logger"] = False
    command.upgrade(config, "head")
    engine = create_engine(url)
    with engine.begin() as connection:
        # Gebruikers weg = ook hun sessies, zoekopdrachten en kandidaten (ON DELETE CASCADE).
        connection.execute(text("DELETE FROM users"))
        connection.execute(text("DELETE FROM source_cache"))
        connection.execute(text("DELETE FROM decision_stats"))
        # Het fouten- en exportlog verwijzen niet naar gebruikers (ze blijven langer bewaard).
        connection.execute(text("DELETE FROM error_log"))
        connection.execute(text("DELETE FROM export_log"))
    engine.dispose()
    return url.render_as_string(hide_password=False)
