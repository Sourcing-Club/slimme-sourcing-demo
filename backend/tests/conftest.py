"""Gedeelde fixtures. Tests gebruiken alleen verzonnen gegevens en doen geen verzoeken naar buiten."""

import os
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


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
    with TestClient(app) as test_client:
        yield test_client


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
