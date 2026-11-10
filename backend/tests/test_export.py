"""CSV-export zonder database: kolommen, Excel-vriendelijk (';' en BOM) en geen formules uit brontekst."""

import csv
import io
import uuid
from datetime import date

import pytest

from app.db import models
from app.services.export import CSV_COLUMNS, csv_cell, csv_filename, to_csv

NAMES = {"linkedin-xray": "LinkedIn (via zoekmachine)", "exa": "Exa (zoeken in gewone taal)"}
QUERIES = {
    "linkedin-xray": '"Inspecteur natuur" site:nl.linkedin.com/in',
    "exa": "Inspecteur natuur die werkt in Nederland",
}


def _candidate(**values) -> tuple[models.Candidate, list[models.CandidateSource]]:
    """Verzonnen kandidaat, gevonden via X-ray en Exa."""
    candidate_id = uuid.uuid4()
    fields = {
        "name": "Fictief Persoon",
        "job_title": "Inspecteur natuur",
        "company": "Provincie Voorbeeld",
        "location": "Utrecht",
        "country": "Nederland",
        "profile_text": "Inspecteur natuur bij Provincie Voorbeeld (verzonnen).",
        "details": {"Opleiding": "Bachelor Bos- en natuurbeheer", "Eerdere functies": "Boswachter bij Voorbeeld"},
    }
    fields.update(values)
    candidate = models.Candidate(id=candidate_id, search_id=uuid.uuid4(), decision="approved", **fields)
    sources = [
        models.CandidateSource(
            candidate_id=candidate_id, source_id="linkedin-xray", url="https://nl.linkedin.com/in/fictief-persoon"
        ),
        models.CandidateSource(candidate_id=candidate_id, source_id="exa", url="https://www.linkedin.com/in/fictief"),
    ]
    return candidate, sources


def _rows(content: bytes) -> list[list[str]]:
    return list(csv.reader(io.StringIO(content.decode("utf-8-sig")), delimiter=";"))


def test_csv_has_semicolons_a_bom_and_the_columns_of_the_bulk_script() -> None:
    content = to_csv([_candidate(details={"Opleiding": "Bachelor", "Sinds": "2019-03 - heden"})], QUERIES, NAMES)

    # Met BOM opent Excel het bestand als UTF-8 (anders worden é en ë rare tekens).
    assert content.startswith(b"\xef\xbb\xbf")
    header, row = _rows(content)
    assert tuple(header) == CSV_COLUMNS
    assert dict(zip(header, row, strict=True)) == {
        "naam": "Fictief Persoon",
        "functie": "Inspecteur natuur",
        "bedrijf": "Provincie Voorbeeld",
        "locatie": "Utrecht",
        "land": "Nederland",
        "opleiding": "Bachelor",
        "eerdere_functies": "",
        "overig": "Sinds: 2019-03 - heden",
        "fragment": "Inspecteur natuur bij Provincie Voorbeeld (verzonnen).",
        "profiel": "https://nl.linkedin.com/in/fictief-persoon",
        "bronnen": "LinkedIn (via zoekmachine), Exa (zoeken in gewone taal)",
        "zoekopdrachten": '"Inspecteur natuur" site:nl.linkedin.com/in | Inspecteur natuur die werkt in Nederland',
    }


def test_only_a_header_without_candidates() -> None:
    assert _rows(to_csv([], QUERIES, NAMES)) == [list(CSV_COLUMNS)]


def test_semicolons_quotes_and_newlines_stay_inside_their_cell() -> None:
    text = 'Regel één; met "aanhalingstekens"\nen een tweede regel'

    [_, row] = _rows(to_csv([_candidate(profile_text=text)], QUERIES, NAMES))

    assert row[CSV_COLUMNS.index("fragment")] == text


@pytest.mark.parametrize("value", ["=1+1", "+31 6 00000000", "-2+3", "@SUM(A1)", "\t=1", "\r=1"])
def test_cells_that_could_be_a_formula_get_an_apostrophe(value: str) -> None:
    assert csv_cell(value) == "'" + value


@pytest.mark.parametrize("value", ["Fictief Persoon", "", "1+1", "info@voorbeeld.example"])
def test_normal_cells_stay_the_same(value: str) -> None:
    assert csv_cell(value) == value


def test_formula_from_a_source_is_harmless_in_the_csv() -> None:
    # Een profieltitel van internet kan alles bevatten, ook een formule die een link opent.
    name = '=HYPERLINK("https://kwaadaardig.example","Klik")'

    [_, row] = _rows(to_csv([_candidate(name=name)], QUERIES, NAMES))

    assert row[0] == "'" + name


@pytest.mark.parametrize(
    ("title", "filename"),
    [
        (
            "Inspecteur natuur (36 uur) – Provincie Voorbeeld",
            "kandidaten-inspecteur-natuur-36-uur-provincie-2026-11-10.csv",
        ),
        ("Dierenarts één", "kandidaten-dierenarts-een-2026-11-10.csv"),
        ('Titel"\r\nSet-Cookie: x', "kandidaten-titel-set-cookie-x-2026-11-10.csv"),
        ("!!!", "kandidaten-export-2026-11-10.csv"),
    ],
)
def test_csv_filename_is_short_and_safe_for_a_header(title: str, filename: str) -> None:
    assert csv_filename(title, date(2026, 11, 10)) == filename
