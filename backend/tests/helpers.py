"""Hulpjes voor tests van bronnen: nep-tijd, voorbeeldantwoorden en een context met een nep-netwerk."""

import asyncio
import json
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx2

from app.ai.openwebui import OpenWebUIClient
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


# ---------- ORCID ----------

ORCID_TOKEN = "nep-token-voor-tests"


class FakeOrcid:
    """Nep-ORCID: token, expanded-search en /record. `requests` bewaart wat de backend stuurde."""

    def __init__(
        self,
        *,
        search: dict[str, Any] | None = None,
        records: dict[str, Any] | None = None,
        record_status: dict[str, int] | None = None,
    ) -> None:
        self.search = search or fixture_json("orcid_expanded_search.json")
        self.records = records or fixture_json("orcid_records.json")
        self.record_status = record_status or {}
        self.search_status = 200
        self.requests: list[httpx2.Request] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        path = request.url.path
        if request.url.host == "orcid.org" and path == "/oauth/token":
            return httpx2.Response(
                200, json={"access_token": ORCID_TOKEN, "token_type": "bearer", "scope": "/read-public"}
            )
        if path == "/v3.0/expanded-search/":
            if self.search_status != 200:
                return httpx2.Response(self.search_status, json={})
            start, rows = int(request.url.params["start"]), int(request.url.params["rows"])
            results = self.search["expanded-result"][start : start + rows]
            return httpx2.Response(200, json={"num-found": self.search["num-found"], "expanded-result": results})
        orcid = path.removeprefix("/v3.0/").removesuffix("/record")
        if status := self.record_status.get(orcid):
            return httpx2.Response(status, json={})
        return httpx2.Response(200, json=self.records[orcid])

    def paths(self) -> list[str]:
        return [request.url.path for request in self.requests]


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


def make_pdf(pages: list[list[str]]) -> bytes:
    """Een kleine, geldige pdf met tekst (Helvetica), per pagina een lijst regels. Zo testen we het lezen zonder
    echte bestanden in de repo."""

    def escape(line: str) -> str:
        return line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    bodies: dict[int, bytes] = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    }
    kids = []
    for index, lines in enumerate(pages):
        page, content = 4 + 2 * index, 5 + 2 * index
        kids.append(f"{page} 0 R")
        text = " ".join(f"({escape(line)}) Tj T*" for line in lines)
        stream = f"BT /F1 11 Tf 14 TL 72 770 Td {text} ET".encode("cp1252")
        bodies[page] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> "
            f"/Contents {content} 0 R >>"
        ).encode()
        bodies[content] = b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream"
    bodies[2] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>".encode()

    out = bytearray(b"%PDF-1.4\n")
    offsets: dict[int, int] = {}
    for number in sorted(bodies):
        offsets[number] = len(out)
        out += b"%d 0 obj\n" % number + bodies[number] + b"\nendobj\n"
    xref, size = len(out), max(bodies) + 1
    out += b"xref\n0 %d\n0000000000 65535 f \n" % size
    for number in range(1, size):
        out += b"%010d 00000 n \n" % offsets[number]
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (size, xref)
    return bytes(out)


def make_docx(paragraphs: list[str], table: list[list[str]] | None = None) -> bytes:
    """Een docx met alinea's (en eventueel een tabel erna), gemaakt met python-docx."""
    import io

    import docx

    document = docx.Document()
    for paragraph in paragraphs:
        document.add_paragraph(paragraph)
    if table:
        grid = document.add_table(rows=len(table), cols=len(table[0]))
        for row, values in zip(grid.rows, table, strict=True):
            for cell, value in zip(row.cells, values, strict=True):
                cell.text = value
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


# ---------- taalmodel ----------

OPENWEBUI_URL = "https://openwebui.test"
OPENWEBUI_API_KEY = "nep-sleutel-123"
TEST_MODEL = "nep-model:1b"


def ai_settings(**overrides: Any) -> Settings:
    """Instellingen met het taalmodel aan, los van .env en omgevingsvariabelen."""
    values: dict[str, Any] = {
        "database_url": None,
        "ai_enabled": True,
        "openwebui_url": OPENWEBUI_URL,
        "openwebui_api_key": OPENWEBUI_API_KEY,
        "openwebui_model": TEST_MODEL,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


class FakeOpenWebUI:
    """Nep-Open WebUI. /api/chat/completions geeft `answer` terug als antwoord van het model; /api/models de lijst
    met modellen. Zonder de juiste sleutel komt er 401 terug.

    Er gaat niets naar een echt model. `requests` bewaart wat de backend stuurde, zodat een test kan nakijken dat
    er geen contactgegevens in staan.
    """

    def __init__(self, answer: Any = None, *, status: int = 200, error: Exception | None = None) -> None:
        self.answer = answer
        self.status = status
        self.error = error
        self.models = [TEST_MODEL]
        self.finish_reason = "stop"
        self.requests: list[httpx2.Request] = []
        # Als dit gezet is, wacht elk antwoord van het model tot de test het vrijgeeft (zo zie je 'running').
        self.release: asyncio.Event | None = None

    async def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        if self.error is not None:
            raise self.error
        if request.headers.get("Authorization") != f"Bearer {OPENWEBUI_API_KEY}":
            return httpx2.Response(401, json={"detail": "Not authenticated"})
        if request.url.path == "/api/models":
            return httpx2.Response(200, json={"data": [{"id": name, "name": name} for name in self.models]})
        if self.release is not None:
            await self.release.wait()
        if self.status != 200:
            return httpx2.Response(self.status, json={"detail": "nep-fout"})
        content = self.answer if isinstance(self.answer, str) else json.dumps(self.answer)
        return httpx2.Response(
            200,
            json={
                "model": TEST_MODEL,
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": content},
                        "finish_reason": self.finish_reason,
                    }
                ],
                "usage": {"prompt_tokens": 321, "completion_tokens": 123},
            },
        )

    def chat_bodies(self) -> list[dict[str, Any]]:
        """Wat de backend naar het model stuurde, per aanroep."""
        return [json.loads(request.content) for request in self.requests if request.url.path == "/api/chat/completions"]


@asynccontextmanager
async def openwebui_client(
    handler: Callable[..., Any], settings: Settings | None = None, time: FakeTime | None = None
) -> AsyncIterator[OpenWebUIClient]:
    """Een client die met de nep-Open WebUI praat. Met `time` kost wachten geen echte tijd."""
    time = time or FakeTime()
    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http:
        limiters = RateLimiters(clock=time.clock, sleep=time.sleep)
        yield OpenWebUIClient(settings or ai_settings(), http, limiters.get("openwebui"), clock=time.clock)


class FakeErrorLog:
    """Vangt op wat naar het foutenlog van scherm 8 zou gaan."""

    def __init__(self) -> None:
        self.records: list[tuple[str, str]] = []

    async def record(self, event: str, message: str, *, source_id: str | None = None) -> None:
        self.records.append((event, message))
