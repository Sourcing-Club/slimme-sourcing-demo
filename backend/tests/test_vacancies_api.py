"""POST /api/v1/vacancies/analyze: tekst of een bestand naar een voorstel voor het zoekprofiel (scherm 3)."""

import json
import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.logging import JsonFormatter
from tests.helpers import make_docx, make_pdf

ANALYZE = "/api/v1/vacancies/analyze"
VACANCY = (Path(__file__).parent / "fixtures" / "vacature_inspecteur.txt").read_text(encoding="utf-8")
PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def test_analyze_needs_a_login(client: TestClient) -> None:
    assert client.post(ANALYZE, data={"vacancyText": VACANCY}).status_code == 401


def test_pasted_text_gives_a_proposal(recruiter_client: TestClient) -> None:
    response = recruiter_client.post(ANALYZE, data={"vacancyText": VACANCY})

    assert response.status_code == 200
    proposal = response.json()
    assert (proposal["jobTitle"], proposal["educationLevel"], proposal["keywords"]) == (
        "Inspecteur natuur",
        "hbo",
        ["BOA"],
    )
    assert proposal["requirements"][0] == {
        "label": "Je hebt een hbo-opleiding Bos- en natuurbeheer.",
        "kind": "education",
        "mustHave": True,
    }
    # Gemaakt met regels, niet door een taalmodel: geen AI-label nodig.
    assert proposal["aiGenerated"] is False


@pytest.mark.parametrize(
    ("filename", "content", "content_type"),
    [
        ("vacature.docx", make_docx(VACANCY.splitlines()), DOCX),
        ("vacature.pdf", make_pdf([VACANCY.splitlines()]), PDF),
    ],
)
def test_file_gives_the_same_proposal_as_the_text(
    recruiter_client: TestClient, filename: str, content: bytes, content_type: str
) -> None:
    from_text = recruiter_client.post(ANALYZE, data={"vacancyText": VACANCY}).json()

    response = recruiter_client.post(ANALYZE, files={"vacancyFile": (filename, content, content_type)})

    assert response.status_code == 200
    assert response.json() == from_text


@pytest.mark.parametrize(
    ("data", "files", "status", "invalid"),
    [
        ({}, None, 422, None),
        ({"vacancyText": VACANCY, "vacancyUrl": "https://werkenbij.example/1"}, None, 422, None),
        (
            {"vacancyUrl": "https://werkenbij.example/1"},
            None,
            422,
            {"name": "vacancyUrl", "reason": "nog niet mogelijk"},
        ),
        ({}, {"vacancyFile": ("foto.png", b"\x89PNG\r\n\x1a\n0000", "image/png")}, 415, None),
        ({}, {"vacancyFile": ("vacature.pdf", b"%PDF-1.7 kapot", PDF)}, 422, None),
        ({"vacancyText": "(36 uur)"}, None, 422, None),
    ],
)
def test_wrong_input_gets_a_dutch_message(
    recruiter_client: TestClient, data: dict, files: dict | None, status: int, invalid: dict | None
) -> None:
    response = recruiter_client.post(ANALYZE, data=data, files=files)

    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["detail"]
    if invalid:
        assert invalid in response.json()["invalidParams"]


def test_wrong_file_type_names_the_field(recruiter_client: TestClient) -> None:
    response = recruiter_client.post(ANALYZE, files={"vacancyFile": ("vacature.doc", b"\xd0\xcf\x11\xe0" + b"0" * 64)})

    assert response.json()["title"] == "Dit soort bestand kan de server niet lezen"
    assert response.json()["invalidParams"] == [{"name": "vacancyFile", "reason": "geen pdf of docx"}]


def test_vacancy_text_is_not_logged(recruiter_client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)

    recruiter_client.post(ANALYZE, files={"vacancyFile": ("vacature.docx", make_docx(VACANCY.splitlines()), DOCX)})

    lines = [JsonFormatter().format(record) for record in caplog.records]
    analyzed = [json.loads(line) for line in lines if '"vacancy.analyzed"' in line]
    assert [(entry["input"], entry["requirementCount"]) for entry in analyzed] == [("docx", 6)]
    for forbidden in ("Inspecteur", "Contactpersoon", "06-12345678", "hbo-opleiding"):
        assert not any(forbidden in line for line in lines), forbidden
