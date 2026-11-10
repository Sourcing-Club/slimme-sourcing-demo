"""Export van goedgekeurde kandidaten (scherm 7): JSON voor het Word-bestand van de frontend, of CSV.

Alleen goedgekeurde kandidaten: de recruiter heeft over elke kandidaat in de export beslist. Elke export komt in het
exportlog (AVG: verantwoordingsplicht), zonder kandidaatgegevens.
"""

import csv
import io
import re
import unicodedata
import uuid
from datetime import date, datetime, timedelta

from app.db import models
from app.schemas.exports import ExportCandidate
from app.services.candidates import CandidateRows, to_schema
from app.sources.profiles import EARLIER_ROLES, EDUCATION

# Dezelfde kolommen als kandidaten_bulk.py, plus land en overig (de rest van `details`).
CSV_COLUMNS = (
    "naam",
    "functie",
    "bedrijf",
    "locatie",
    "land",
    "opleiding",
    "eerdere_functies",
    "overig",
    "fragment",
    "profiel",
    "bronnen",
    "zoekopdrachten",
)
# Zo begint een formule in Excel of LibreOffice (OWASP: CSV injection).
_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")
FILENAME_TITLE_LENGTH = 40


def export_candidate(candidate: models.Candidate, sources: list[models.CandidateSource]) -> ExportCandidate:
    full = to_schema(candidate, sources)
    return ExportCandidate(
        id=full.id,
        name=full.name,
        headline=full.headline,
        country=full.country,
        sources=full.sources,
        decision=full.decision,
    )


def csv_cell(value: str) -> str:
    """Tekst van een bron mag in een spreadsheet nooit als formule draaien: dan eerst een apostrof ervoor."""
    return "'" + value if value.startswith(_FORMULA_START) else value


def to_csv(rows: CandidateRows, queries: dict[str, str], source_names: dict[str, str]) -> bytes:
    """CSV met ';' en UTF-8 met BOM, zoals kandidaten_bulk.py: zo opent Excel hem goed, ook met é en ë.

    `queries` is per zoekmethode de zoekopdracht zoals die naar de dienst ging; `source_names` de naam per methode.
    """
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
    writer.writerow(CSV_COLUMNS)
    for candidate, sources in rows:
        details = dict(candidate.details or {})
        education = details.pop(EDUCATION, "")
        earlier = details.pop(EARLIER_ROLES, "")
        method_ids = list(dict.fromkeys(source.source_id for source in sources))
        values = (
            candidate.name,
            candidate.job_title,
            candidate.company,
            candidate.location,
            candidate.country,
            education,
            earlier,
            " | ".join(f"{label}: {value}" for label, value in details.items()),
            candidate.profile_text,
            sources[0].url if sources else "",
            ", ".join(source_names.get(method_id, method_id) for method_id in method_ids),
            " | ".join(queries[method_id] for method_id in method_ids if method_id in queries),
        )
        writer.writerow([csv_cell(value) for value in values])
    return buffer.getvalue().encode("utf-8-sig")


def csv_filename(vacancy_title: str, day: date) -> str:
    """Bijv. 'kandidaten-inspecteur-natuur-2026-11-10.csv'. Alleen letters, cijfers en '-' (veilig in elke header)."""
    ascii_title = unicodedata.normalize("NFKD", vacancy_title).encode("ascii", "ignore").decode().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_title).strip("-")
    if len(slug) > FILENAME_TITLE_LENGTH:
        # Afkappen tussen twee woorden.
        slug = slug[: FILENAME_TITLE_LENGTH + 1].rsplit("-", 1)[0][:FILENAME_TITLE_LENGTH]
    return f"kandidaten-{slug or 'export'}-{day.isoformat()}.csv"


def log_entry(
    user: models.User, search: models.Search, export_format: str, count: int, now: datetime, retention_days: int
) -> models.ExportLogEntry:
    """Regel voor het exportlog: wie, welke zoekopdracht, hoe laat en hoeveel kandidaten. Geen kandidaatgegevens."""
    return models.ExportLogEntry(
        id=uuid.uuid4(),
        exported_at=now,
        user_id=user.id,
        user_email=user.email,
        search_id=search.id,
        vacancy_title=search.vacancy_title,
        format=export_format,
        candidate_count=count,
        expires_at=now + timedelta(days=retention_days),
    )
