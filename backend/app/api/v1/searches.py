"""Zoekopdrachten (#164): overzicht, starten, status en kandidaten (docs/backend-contract.md 4 en 5, scherm 4 en 5)."""

import logging
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import Form, Request, Response
from pydantic import ValidationError
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DbSession
from app.api.routing import api_router
from app.api.v1.vacancies import VacancyFileField, VacancyText, VacancyUrl, has_vacancy, read_vacancy
from app.core.errors import AppError, InvalidParam, reason_for
from app.core.text import minutes_text
from app.db import models
from app.schemas.candidates import Candidate
from app.schemas.searches import CreatedSearch, Region, Search, SearchSummary, SourceProgress
from app.schemas.vacancies import VacancyProfile
from app.services.candidates import load_candidates, to_schema
from app.services.searches import SearchRuntime, SourcePlan, start_search
from app.services.vacancy import VacancyTextError, sanitize_profile
from app.sources import ALL_SOURCES, enabled_sources
from app.sources.base import Source

logger = logging.getLogger(__name__)

router = api_router("/searches", tag="zoekopdrachten")

CRITERIA_OR_VACANCY = "Stuur het gecontroleerde zoekprofiel (criteria) of de vacature, niet allebei."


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
    vacancy_text: VacancyText = None,
    vacancy_url: VacancyUrl = None,
    vacancy_file: VacancyFileField = None,
    criteria: Annotated[str | None, Form(max_length=30_000)] = None,
) -> CreatedSearch:
    """Start een zoekopdracht (scherm 3): 202 met het id. De zoekopdracht loopt daarna op de achtergrond.

    Twee manieren:
    - `criteria`: het zoekprofiel dat de recruiter heeft gecontroleerd (JSON, de vorm van `profile` uit
      POST /vacancies/analyses). De vacature zelf stuur je dan niet mee.
    - of precies één van `vacancyText` en `vacancyFile` (pdf of docx, max. 5 MB). De backend haalt het zoekprofiel
      er dan met vaste regels uit. Een link (`vacancyUrl`) kan nog niet.

    Elke gekozen methode zoekt op het profiel. Het staat daarna bij de zoekopdracht (`criteria` in
    GET /searches/{id}).
    """
    sources = _chosen_sources(request, method_ids)
    runtime: SearchRuntime = request.app.state.search_runtime
    await _check_search_limit(db, user, runtime.settings.searches_per_hour)
    if criteria:
        if has_vacancy(vacancy_text, vacancy_url, vacancy_file):
            raise AppError(422, detail=CRITERIA_OR_VACANCY)
        vacancy = _checked_profile(criteria)
    else:
        _, vacancy = await read_vacancy(vacancy_text, vacancy_url, vacancy_file)
    plans = [SourcePlan(source=source, options=source.options_for_vacancy(vacancy, region)) for source in sources]
    search = await start_search(
        runtime, db, user, vacancy, region, plans, profile_source="checked" if criteria else "rules"
    )
    return CreatedSearch(id=search.id)


def _checked_profile(raw: str) -> VacancyProfile:
    """Het zoekprofiel dat scherm 3 meestuurt. Het komt van buiten: dus opnieuw controleren en opschonen."""
    try:
        return sanitize_profile(VacancyProfile.model_validate_json(raw))
    except ValidationError as exc:
        invalid = [
            InvalidParam(name=".".join(["criteria", *map(str, error["loc"])]), reason=reason_for(error["type"]))
            for error in exc.errors()
        ]
        names = ", ".join(dict.fromkeys(param.name for param in invalid))
        raise AppError(
            422, detail=f"Het zoekprofiel klopt niet. Controleer: {names}.", invalid_params=invalid
        ) from None
    except VacancyTextError as exc:
        raise AppError(
            422, detail=str(exc), invalid_params=[InvalidParam(name="criteria.jobTitle", reason="te kort")]
        ) from None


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


def _chosen_sources(request: Request, method_ids: list[str]) -> list[Source]:
    """De gekozen zoekmethoden. Onbekend of niet beschikbaar: 422 met de naam van het veld."""
    settings = request.app.state.settings
    sources = {source.id: source for source in enabled_sources(settings)}
    chosen: list[Source] = []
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
        chosen.append(source)
    if not chosen:
        raise AppError(
            422,
            detail="Kies minstens één zoekmethode.",
            invalid_params=[InvalidParam(name="methodIds", reason="verplicht")],
        )
    return chosen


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
        match_status=search.match_status,
        criteria=VacancyProfile.model_validate(search.criteria) if search.criteria else None,
    )


@router.get("/{search_id}/candidates", response_model=list[Candidate], summary="Kandidaten van een zoekopdracht")
async def list_candidates(search_id: UUID, user: CurrentUser, db: DbSession) -> list[Candidate]:
    """Alle kandidaten die nog niet zijn afgewezen (scherm 5): eerst per groep en score, daarna in de volgorde waarin
    de bronnen ze vonden."""
    search = await own_search(db, search_id, user)
    return [to_schema(candidate, sources) for candidate, sources in await load_candidates(db, search.id)]
