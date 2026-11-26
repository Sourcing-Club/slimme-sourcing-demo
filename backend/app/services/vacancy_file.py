"""Tekst uit een vacaturebestand halen: pdf of docx (scherm 3).

Het bestand komt van buiten, dus voorzichtig:
- alleen pdf en docx, herkend aan de inhoud (niet aan de naam of het Content-Type);
- max. 5 MB, max. MAX_PAGES pagina's en max. MAX_CHARS tekens tekst;
- een docx is een zip: eerst kijken hoe groot hij uitgepakt wordt (zip-bom);
- een scan (alleen plaatjes) of een pdf met wachtwoord geeft een nette melding.

Het bestand en de tekst worden nergens bewaard of gelogd: er kan een contactpersoon in staan.
"""

import io
import zipfile
from dataclasses import dataclass
from typing import Literal

import docx
from docx.table import Table
from pypdf import PdfReader

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_PAGES = 20
# Zelfde grens als bij geplakte tekst (vacancyText).
MAX_CHARS = 50_000
# Een docx van 5 MB wordt uitgepakt zelden groter dan dit; een zip-bom wel.
MAX_UNZIPPED_BYTES = 30 * 1024 * 1024

PASTE_INSTEAD = "Plak de tekst van de vacature."


class VacancyFileError(Exception):
    """Het bestand kan niet gelezen worden. `status` en `detail` gaan zo naar de gebruiker (problem+json)."""

    def __init__(self, status: int, detail: str, reason: str) -> None:
        super().__init__(detail)
        self.status = status
        self.detail = detail
        # Korte reden bij het veld vacancyFile (invalidParams).
        self.reason = reason


@dataclass(frozen=True)
class VacancyFile:
    text: str
    kind: Literal["pdf", "docx"]
    pages: int | None = None


def read_vacancy_file(data: bytes) -> VacancyFile:
    """De tekst uit een pdf of docx. Gooit VacancyFileError met een Nederlandse melding als dat niet lukt."""
    if len(data) > MAX_FILE_BYTES:
        raise VacancyFileError(413, "Kies een bestand van maximaal 5 MB.", "te groot")
    if data.startswith(b"%PDF-"):
        result = _read_pdf(data)
    elif data.startswith(b"PK\x03\x04"):
        result = VacancyFile(text=_read_docx(data), kind="docx")
    elif data.startswith(b"\xd0\xcf\x11\xe0"):
        raise VacancyFileError(
            415,
            "Een oud Word-bestand (.doc) kan de backend niet lezen. Sla het op als docx of pdf.",
            "geen pdf of docx",
        )
    else:
        raise VacancyFileError(415, "Kies een pdf- of docx-bestand.", "geen pdf of docx")
    text = result.text.strip()
    if not text:
        raise VacancyFileError(
            422,
            f"In dit bestand staat geen tekst die de backend kan lezen (bijvoorbeeld een scan). {PASTE_INSTEAD}",
            "geen tekst",
        )
    return VacancyFile(text=text[:MAX_CHARS], kind=result.kind, pages=result.pages)


def _read_pdf(data: bytes) -> VacancyFile:
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not _open_without_password(reader):
            raise VacancyFileError(
                422, f"Dit bestand is beveiligd met een wachtwoord. {PASTE_INSTEAD}", "beveiligd met een wachtwoord"
            )
        pages = reader.pages
        text = "\n".join(page.extract_text() or "" for page in list(pages)[:MAX_PAGES])
        return VacancyFile(text=text, kind="pdf", pages=len(pages))
    except VacancyFileError:
        raise
    except Exception:
        # Kapotte of vreemde pdf. De tekst van de fout zeggen we niet: die kan iets uit het bestand bevatten.
        raise _unreadable() from None


def _open_without_password(reader: PdfReader) -> bool:
    """Sommige pdf's zijn 'versleuteld' met een leeg wachtwoord (alleen rechten, bijv. niet printen)."""
    try:
        return bool(reader.decrypt(""))
    except Exception:
        return False


def _read_docx(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            members = archive.infolist()
            names = {member.filename for member in members}
            unzipped = sum(member.file_size for member in members)
    except zipfile.BadZipFile:
        raise _unreadable() from None
    if "word/document.xml" not in names:
        # Wel een zip, maar geen Word-bestand (bijv. xlsx of odt).
        raise VacancyFileError(415, "Kies een pdf- of docx-bestand.", "geen pdf of docx")
    if unzipped > MAX_UNZIPPED_BYTES:
        raise VacancyFileError(422, f"Dit bestand is uitgepakt te groot om te lezen. {PASTE_INSTEAD}", "te groot")
    try:
        document = docx.Document(io.BytesIO(data))
        lines: list[str] = []
        for block in document.iter_inner_content():
            if isinstance(block, Table):
                lines.extend(_table_lines(block))
            else:
                lines.append(block.text)
    except Exception:
        raise _unreadable() from None
    return "\n".join(lines)


def _table_lines(table: Table) -> list[str]:
    """Per rij één regel. Samengevoegde cellen geeft python-docx per kolom terug; die tellen we één keer."""
    lines = []
    for row in table.rows:
        cells = list(dict.fromkeys(cell.text.strip() for cell in row.cells if cell.text.strip()))
        if cells:
            lines.append(" | ".join(cells))
    return lines


def _unreadable() -> VacancyFileError:
    return VacancyFileError(422, f"Dit bestand kan de backend niet lezen. {PASTE_INSTEAD}", "niet te lezen")
