"""Export (scherm 7, #163): goedgekeurde kandidaten als JSON (de frontend maakt er een Word-bestand van) of als CSV.

Elke export komt in het exportlog van scherm 8 (AVG: verantwoordingsplicht). Lukt dat niet, dan is er geen export.
"""

import logging
from datetime import UTC, datetime
from uuid import UUID

from fastapi import Request, Response
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.api.routing import api_router
from app.api.v1.searches import own_search
from app.core.errors import AppError
from app.db import models
from app.schemas.exports import ExportData
from app.services.candidates import AMSTERDAM, CandidateRows, load_candidates
from app.services.export import csv_filename, export_candidate, log_entry, to_csv
from app.sources import ALL_SOURCES

logger = logging.getLogger(__name__)

router = api_router("/searches", tag="export")

# In een export staan persoonsgegevens: niet bewaren in de cache van de browser of een proxy.
NO_STORE = {"Cache-Control": "no-store"}


async def _approved(db: DbSession, search_id: UUID, user: models.User) -> tuple[models.Search, CandidateRows]:
    """De goedgekeurde kandidaten van een eigen zoekopdracht die klaar is."""
    search = await own_search(db, search_id, user)
    if search.status == "running":
        raise AppError(409, title="De zoekopdracht loopt nog", detail="Exporteren kan als de zoekopdracht klaar is.")
    return search, await load_candidates(db, search.id, approved_only=True)


async def _log_export(
    request: Request, db: DbSession, user: models.User, search: models.Search, export_format: str, count: int
) -> datetime:
    now = datetime.now(UTC)
    db.add(log_entry(user, search, export_format, count, now, request.app.state.settings.retention_log_days))
    await db.commit()
    logger.info(
        "Kandidaten geëxporteerd",
        extra={
            "fields": {
                "event": "search.exported",
                "searchId": str(search.id),
                "userId": str(user.id),
                "format": export_format,
                "candidateCount": count,
            }
        },
    )
    return now


@router.get("/{search_id}/export", response_model=ExportData, summary="Goedgekeurde kandidaten exporteren")
async def export_json(
    search_id: UUID, request: Request, response: Response, user: CurrentUser, db: DbSession
) -> ExportData:
    """Alleen de goedgekeurde kandidaten, voor het Word-bestand van scherm 7. `409` zolang de zoekopdracht loopt."""
    search, rows = await _approved(db, search_id, user)
    candidates = [export_candidate(candidate, sources) for candidate, sources in rows]
    now = await _log_export(request, db, user, search, "json", len(candidates))
    response.headers.update(NO_STORE)
    return ExportData(search_id=search.id, vacancy_title=search.vacancy_title, generated_at=now, candidates=candidates)


@router.get(
    "/{search_id}/export.csv",
    response_class=Response,
    summary="Goedgekeurde kandidaten als CSV",
    responses={
        200: {
            "content": {"text/csv": {"schema": {"type": "string"}}},
            "description": "CSV met ';' en UTF-8 met BOM (opent goed in Excel)",
        }
    },
)
async def export_csv(search_id: UUID, request: Request, user: CurrentUser, db: DbSession) -> Response:
    """Dezelfde kandidaten als de JSON-export, met de kolommen van kandidaten_bulk.py. Een cel die met `=`, `+`, `-`
    of `@` begint, krijgt een `'` ervoor, zodat een spreadsheet hem niet als formule uitvoert."""
    search, rows = await _approved(db, search_id, user)
    sources = await db.scalars(select(models.SearchSource).where(models.SearchSource.search_id == search.id))
    content = to_csv(
        rows,
        queries={row.source_id: row.query for row in sources if row.query},
        source_names={source.id: source.name for source in ALL_SOURCES},
    )
    now = await _log_export(request, db, user, search, "csv", len(rows))
    filename = csv_filename(search.vacancy_title, now.astimezone(AMSTERDAM).date())
    return Response(
        content,
        media_type="text/csv",
        headers={**NO_STORE, "Content-Disposition": f'attachment; filename="{filename}"'},
    )
