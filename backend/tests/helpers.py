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
