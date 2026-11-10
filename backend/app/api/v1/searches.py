"""Zoekopdrachten (#164): overzicht, starten, status en kandidaten (docs/backend-contract.md 4 en 5, scherm 4 en 5)."""

import logging
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import File, Form, Request, Response, UploadFile
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DbSession
from app.api.routing import api_router
from app.core.errors import AppError, InvalidParam
from app.core.text import minutes_text
from app.db import models
from app.schemas.candidates import Candidate
from app.schemas.searches import CreatedSearch, Region, Search, SearchSummary, SourceProgress
from app.services.candidates import load_candidates, to_schema
from app.services.searches import SearchRuntime, SourcePlan, start_search
from app.services.vacancy import search_term, vacancy_title
from app.sources import ALL_SOURCES, enabled_sources

logger = logging.getLogger(__name__)

router = api_router("/searches", tag="zoekopdrachten")

ONLY_TEXT_FOR_NOW = "Plak voorlopig de tekst van de vacature. Een link of bestand kan de backend nog niet lezen."


async def own_search(db: DbSession, search_id: UUID, user: models.User) -> models.Search:
    """De zoekopdracht van deze gebruiker. Van een ander (of onbekend): 404, zodat je niet kunt raden wat bestaat."""
    search = await db.scalar(
        select(models.Search).where(models.Search.id == search_id, models.Search.user_id == user.id)
    )
    if search is None:
        raise AppError(404)
    return search


@router.get("", response_model=list[SearchSummary], summary="Eigen zoekopdrachten")
async def list_searches(user: CurrentUser, db: DbSession) -> list[SearchSummary]:
    """De zoekopdrachten van de ingelogde gebruiker, nieuwste eerst (scherm 2)."""
    rows = await db.scalars(
        select(models.Search).where(models.Search.user_id == user.id).order_by(models.Search.created_at.desc())
    )
    return [SearchSummary.model_validate(row, from_attributes=True) for row in rows]


@router.post("", status_code=202, response_model=CreatedSearch, summary="Zoekopdracht starten")
async def create_search(
    request: Request,
    user: CurrentUser,
    db: DbSession,
    region: Annotated[Region, Form()],
    method_ids: Annotated[list[str], Form(alias="methodIds")],
    vacancy_text: Annotated[str | None, Form(alias="vacancyText", max_length=50_000)] = None,
    vacancy_url: Annotated[str | None, Form(alias="vacancyUrl", max_length=2000)] = None,
    vacancy_file: Annotated[UploadFile | None, File(alias="vacancyFile")] = None,
) -> CreatedSearch:
    """Start een zoekopdracht (scherm 3): 202 met het id. De zoekopdracht loopt daarna op de achtergrond.

    Precies één van `vacancyText`, `vacancyUrl` en `vacancyFile`; voorlopig kan de backend alleen tekst lezen.
    De functietitel uit de eerste regel van de vacature wordt de zoekterm voor elke gekozen methode.
    """
    given = [value for value in (vacancy_text, vacancy_url, vacancy_file) if value not in (None, "")]
    if len(given) != 1:
        raise AppError(422, detail="Vul precies één van deze in: de tekst, een link of een bestand van de vacature.")
    if vacancy_text is None or not vacancy_text.strip():
        raise AppError(422, detail=ONLY_TEXT_FOR_NOW)
    title = vacancy_title(vacancy_text)
    term = search_term(title)
    if len(term) < 2:
        raise AppError(422, detail="Zet de functietitel op de eerste regel van de vacature.")

    plans = _plans(request, method_ids, term, region)
    runtime: SearchRuntime = request.app.state.search_runtime
    await _check_search_limit(db, user, runtime.settings.searches_per_hour)
    search = await start_search(runtime, db, user, title, region, plans)
    return CreatedSearch(id=search.id)


async def _check_search_limit(db: DbSession, user: models.User, per_hour: int) -> None:
    """Max. `per_hour` zoekopdrachten per gebruiker per uur (SEARCHES_PER_HOUR). Met Exa aan kost elke zoekopdracht
    tegoed, en de cache helpt alleen bij precies dezelfde zoekterm. Daarboven: 429 met Retry-After."""
    now = datetime.now(UTC)
    count, oldest = (
        await db.execute(
            select(func.count(), func.min(models.Search.created_at)).where(
                models.Search.user_id == user.id, models.Search.created_at > now - timedelta(hours=1)
            )
        )
    ).one()
    if count < per_hour:
        return
    wait = max(60, int((oldest + timedelta(hours=1) - now).total_seconds()))
    logger.warning(
        "Grens op zoekopdrachten bereikt",
        extra={"fields": {"event": "search.limit_reached", "userId": str(user.id), "limit": per_hour}},
    )
    raise AppError(
        429,
        title=f"Te veel zoekopdrachten. Probeer het over {minutes_text(wait)} opnieuw.",
        detail=f"Je kunt max. {per_hour} zoekopdrachten per uur starten.",
        headers={"Retry-After": str(wait)},
    )


def _plans(request: Request, method_ids: list[str], term: str, region: str) -> list[SourcePlan]:
    """Per gekozen zoekmethode de opties. Onbekend of niet beschikbaar: 422 met de naam van het veld."""
    settings = request.app.state.settings
    sources = {source.id: source for source in enabled_sources(settings)}
    plans: list[SourcePlan] = []
    for method_id in dict.fromkeys(method_ids):
        source = sources.get(method_id)
        if source is None:
            raise AppError(
                422,
                detail=f"Onbekende zoekmethode: {method_id[:40]}.",
                invalid_params=[InvalidParam(name="methodIds", reason="onbekende zoekmethode")],
            )
        if reason := source.unavailable_reason(settings):
            raise AppError(
                422,
                detail=f"{source.name} kan nu niet zoeken. {reason}",
                invalid_params=[InvalidParam(name="methodIds", reason="zoekmethode nu niet beschikbaar")],
            )
        plans.append(SourcePlan(source=source, options=source.options_for_vacancy(term, region)))
    if not plans:
        raise AppError(
            422,
            detail="Kies minstens één zoekmethode.",
            invalid_params=[InvalidParam(name="methodIds", reason="verplicht")],
        )
    return plans


@router.get(
    "/{search_id}",
    response_model=Search,
    summary="Status van een zoekopdracht",
    responses={202: {"model": Search, "description": "De zoekopdracht loopt nog"}},
)
async def get_search(search_id: UUID, response: Response, user: CurrentUser, db: DbSession) -> Search:
    """Status per zoekmethode (scherm 4). Zolang de zoekopdracht loopt: 202 (AOE §5.1); de frontend vraagt opnieuw."""
    search = await own_search(db, search_id, user)
    sources = await db.scalars(
        select(models.SearchSource)
        .where(models.SearchSource.search_id == search.id)
        .order_by(models.SearchSource.position)
    )
    if search.status == "running":
        response.status_code = 202
    names = {source.id: source.name for source in ALL_SOURCES}
    return Search(
        **SearchSummary.model_validate(search, from_attributes=True).model_dump(),
        sources=[
            SourceProgress(
                method_id=row.source_id,
                name=names.get(row.source_id, row.source_id),
                status=row.status,
                candidate_count=row.candidate_count,
                message=row.message,
            )
            for row in sources
        ],
    )


@router.get("/{search_id}/candidates", response_model=list[Candidate], summary="Kandidaten van een zoekopdracht")
async def list_candidates(search_id: UUID, user: CurrentUser, db: DbSession) -> list[Candidate]:
    """Alle kandidaten die nog niet zijn afgewezen, in de volgorde waarin de bronnen ze vonden (scherm 5)."""
    search = await own_search(db, search_id, user)
    return [to_schema(candidate, sources) for candidate, sources in await load_candidates(db, search.id)]
