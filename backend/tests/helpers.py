"""Hulpjes voor tests van bronnen: nep-tijd, voorbeeldantwoorden en een context met een nep-netwerk."""

import json
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx2

from app.core.config import Settings
from app.db import models
from app.services.rate_limit import RateLimiters
from app.sources.base import SearchContext

FIXTURES = Path(__file__).parent / "fixtures"


def fixture_json(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class FakeTime:
    """Nep-klok: wachten kost geen echte tijd, en de test ziet hoe lang er gewacht is."""

    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def clock(self) -> float:
        return self.now

    async def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


def source_settings(**overrides: Any) -> Settings:
    """Instellingen voor brontests: alleen SearXNG, los van .env en omgevingsvariabelen."""
    values: dict[str, Any] = {
        "database_url": None,
        "searxng_url": "http://searxng.test:8080",
        "searxng_engines": "duckduckgo,bing",
        "xray_providers": ["searxng"],
        "brave_api_key": None,
        "serper_api_key": None,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


@asynccontextmanager
async def search_context(
    handler: Callable[[httpx2.Request], httpx2.Response], settings: Settings, time: FakeTime
) -> AsyncIterator[SearchContext]:
    """Context waarin elk HTTP-verzoek naar `handler` gaat in plaats van naar internet."""
    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http:
        yield SearchContext(settings=settings, http=http, limiters=RateLimiters(clock=time.clock, sleep=time.sleep))


def fake_user(role: str = "recruiter") -> models.User:
    """Verzonnen ingelogde gebruiker, voor tests die geen database nodig hebben."""
    return models.User(
        id=uuid.UUID(int=1 if role == "recruiter" else 2),
        email=f"{role}@example.org",
        password_hash="",
        role=role,
        is_active=True,
        created_at=datetime(2026, 11, 10, tzinfo=UTC),
    )
