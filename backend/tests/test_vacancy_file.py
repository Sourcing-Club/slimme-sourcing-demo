"""Tekst uit een vacaturebestand halen (pdf en docx), met verzonnen bestanden die de test zelf maakt."""

import io
import zipfile

import pytest
from pypdf import PdfReader, PdfWriter

from app.services.vacancy_file import MAX_CHARS, MAX_FILE_BYTES, MAX_PAGES, VacancyFileError, read_vacancy_file
from tests.helpers import make_docx, make_pdf


def _error(data: bytes) -> VacancyFileError:
    with pytest.raises(VacancyFileError) as caught:
        read_vacancy_file(data)
    return caught.value


def test_pdf_text_is_read_per_page() -> None:
    result = read_vacancy_file(make_pdf([["Inspecteur natuur (verzonnen)", "• Je hebt een hbo-opleiding."], ["Één"]]))

    assert (result.kind, result.pages) == ("pdf", 2)
    assert result.text.splitlines() == ["Inspecteur natuur (verzonnen)", "• Je hebt een hbo-opleiding.", "", "Één"]


def test_docx_text_and_table_are_read_in_order() -> None:
    data = make_docx(["Dierenarts (verzonnen)", "Functie-eisen"], table=[["Opleidingsniveau", "WO"], ["Uren", "36"]])

    result = read_vacancy_file(data)

    assert result.kind == "docx"
    assert result.text.splitlines() == ["Dierenarts (verzonnen)", "Functie-eisen", "Opleidingsniveau | WO", "Uren | 36"]


def test_only_the_first_pages_and_characters_are_read() -> None:
    long_line = "Verzonnen tekst " * 50
    result = read_vacancy_file(make_pdf([[f"Pagina {number}", long_line] for number in range(MAX_PAGES + 5)]))

    assert result.pages == MAX_PAGES + 5
    assert "Pagina 19" in result.text and f"Pagina {MAX_PAGES}" not in result.text
    assert len(result.text) <= MAX_CHARS


@pytest.mark.parametrize(
    ("data", "status", "reason"),
    [
        (b"\x89PNG\r\n\x1a\n" + b"0" * 100, 415, "geen pdf of docx"),
        # Een oud Word-bestand (.doc) heeft een andere opbouw dan docx.
        (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"0" * 100, 415, "geen pdf of docx"),
        (b"%PDF-1.7 verzonnen, maar geen echte pdf", 422, "niet te lezen"),
        (b"PK\x03\x04 kapotte zip", 422, "niet te lezen"),
        (b"%PDF-" + b"0" * MAX_FILE_BYTES, 413, "te groot"),
    ],
)
def test_wrong_broken_or_too_large_files_get_a_clear_message(data: bytes, status: int, reason: str) -> None:
    error = _error(data)

    assert (error.status, error.reason) == (status, reason)
    assert error.detail.endswith(".")


def _zip(members: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in members.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def test_zip_that_is_not_a_word_file_is_refused() -> None:
    # Bijv. een Excel-bestand: ook een zip, maar zonder word/document.xml.
    assert _error(_zip({"xl/workbook.xml": b"<workbook/>"})).status == 415


def test_zip_bomb_is_refused_before_unpacking() -> None:
    # Klein als zip, maar uitgepakt meer dan 30 MB.
    bomb = _zip({"word/document.xml": b" " * (31 * 1024 * 1024)})

    assert len(bomb) < MAX_FILE_BYTES
    assert (_error(bomb).status, _error(bomb).reason) == (422, "te groot")


def test_pdf_with_a_password_gets_a_clear_message() -> None:
    writer = PdfWriter(clone_from=PdfReader(io.BytesIO(make_pdf([["Verzonnen vacature"]]))))
    writer.encrypt("geheim", algorithm="RC4-128")
    buffer = io.BytesIO()
    writer.write(buffer)

    assert _error(buffer.getvalue()).reason == "beveiligd met een wachtwoord"


def test_scan_without_text_asks_to_paste_the_text() -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=595, height=842)
    buffer = io.BytesIO()
    writer.write(buffer)

    error = _error(buffer.getvalue())

    assert (error.status, error.reason) == (422, "geen tekst")
    assert "Plak de tekst van de vacature." in error.detail
