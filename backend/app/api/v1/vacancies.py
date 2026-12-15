"""Vacatures (scherm 3): een vacature analyseren tot een zoekprofiel met eisen en zoektermen.

POST /vacancies/analyses start een analyse met het taalmodel en geeft meteen een id (202). De frontend vraagt de
status op met GET /vacancies/analyses/{id} (AGENTS.md §5: lange taak = 202 en pollen). Dit is voor de latere stap
waarin de recruiter het voorstel controleert; nu analyseert POST /searches de vacature zelf (zie searches.py).
`read_vacancy` en de formuliervelden worden daar ook gebruikt.

De vacature komt als tekst, als bestand (pdf of docx) of als link naar werkenvoornederland.nl. Zonder taalmodel kan
er niets geanalyseerd worden: dan 503.
"""

import asyncio
import logging
import time
from functools import partial
from typing import Annotated
from uuid import UUID

from fastapi import File, Form, Request, Response, UploadFile

from app.ai.openwebui import AiError, OpenWebUIClient
from app.ai.vacancy import AiOutcome, analyze_vacancy
from app.api.deps import CurrentUser
from app.api.routing import api_router
from app.core.errors import AppError, InvalidParam
from app.schemas.searches import Region
from app.schemas.vacancies import VacancyAnalysis
from app.services.error_log import ErrorLog
from app.services.vacancy_analyses import MAX_RUNNING_PER_USER, Analysis, VacancyAnalyses
from app.services.vacancy_file import MAX_FILE_BYTES, PASTE_INSTEAD, VacancyFileError, read_vacancy_file
from app.services.vacancy_page import VacancyPageError, fetch_vacancy_page

logger = logging.getLogger(__name__)

router = api_router("/vacancies", tag="vacatures")

# Een vreemde pdf kan pypdf lang bezighouden; langer laten we de gebruiker niet wachten.
READ_TIMEOUT_SECONDS = 15
ONE_OF_THREE = "Vul precies één van deze in: de tekst, een link of een bestand van de vacature."
AI_OFF = "Het taalmodel staat uit; zonder taalmodel kan de vacature niet worden geanalyseerd. Vraag de beheerder."
TOO_SHORT = "Er staat te weinig tekst in de vacature om te analyseren."
GONE = "Deze analyse bestaat niet (meer). Start de analyse opnieuw."
MIN_CHARS = 20

VacancyText = Annotated[str | None, Form(alias="vacancyText", max_length=50_000)]
VacancyUrl = Annotated[str | None, Form(alias="vacancyUrl", max_length=2000)]
VacancyFileField = Annotated[UploadFile | None, File(alias="vacancyFile")]


def _has_file(file: UploadFile | None) -> bool:
    return file is not None and bool(file.filename or file.size)


async def read_vacancy(request: Request, text: str | None, url: str | None, file: UploadFile | None) -> str:
    """De tekst van de vacature, uit precies één van de drie velden. Een fout wordt problem+json met de naam van
    het veld."""
    given = [value for value in (text, url) if value not in (None, "")] + ([file] if _has_file(file) else [])
    if len(given) != 1:
        raise AppError(422, detail=ONE_OF_THREE)
    started = time.perf_counter()
    if file is not None and _has_file(file):
        kind, content = await _read_file(file)
    elif url:
        kind, content = "url", await _read_page(request, url)
    else:
        kind, content = "text", text or ""
    if len(content.strip()) < MIN_CHARS:
        raise AppError(422, detail=TOO_SHORT)
    # Alleen soort en aantallen: geen tekst uit de vacature.
    logger.info(
        "Vacature gelezen",
        extra={
            "fields": {
                "event": "vacancy.read",
                "input": kind,
                "characters": len(content),
                "durationMs": round((time.perf_counter() - started) * 1000, 1),
            }
        },
    )
    return content


async def _read_file(file: UploadFile) -> tuple[str, str]:
    data = await file.read(MAX_FILE_BYTES + 1)
    try:
        # In een thread, zodat een groot bestand de andere verzoeken niet ophoudt.
        result = await asyncio.wait_for(asyncio.to_thread(read_vacancy_file, data), timeout=READ_TIMEOUT_SECONDS)
    except VacancyFileError as exc:
        raise AppError(
            exc.status, detail=exc.detail, invalid_params=[InvalidParam(name="vacancyFile", reason=exc.reason)]
        ) from None
    except TimeoutError:
        raise AppError(
            422,
            detail=f"Het lezen van dit bestand duurde te lang. {PASTE_INSTEAD}",
            invalid_params=[InvalidParam(name="vacancyFile", reason="te traag")],
        ) from None
    return result.kind, result.text


async def _read_page(request: Request, url: str) -> str:
    http = request.app.state.search_runtime.context.http
    limiter = request.app.state.rate_limiters.get("werkenvoornederland")
    try:
        return await fetch_vacancy_page(http, limiter, url)
    except VacancyPageError as exc:
        raise AppError(
            exc.status,
            title=exc.title,
            detail=exc.detail,
            invalid_params=[InvalidParam(name="vacancyUrl", reason=exc.reason)],
        ) from None


async def _analyze(ai: OpenWebUIClient, error_log: ErrorLog, text: str, region: Region) -> AiOutcome:
    try:
        return await analyze_vacancy(ai, text, region)
    except AiError as exc:
        # De reden is voor de beheerder (scherm 8).
        await error_log.record("ai.failed", f"Taalmodel: {exc.message}")
        raise


def _to_schema(analysis: Analysis) -> VacancyAnalysis:
    return VacancyAnalysis(
        id=analysis.id,
        status=analysis.status,
        profile=analysis.profile,
        model_version=analysis.model_version,
        message=analysis.message,
    )


@router.post(
    "/analyses",
    status_code=202,
    response_model=VacancyAnalysis,
    summary="Vacature analyseren (eisen en zoektermen)",
)
async def start_analysis(
    request: Request,
    user: CurrentUser,
    vacancy_text: VacancyText = None,
    vacancy_url: VacancyUrl = None,
    vacancy_file: VacancyFileField = None,
    region: Annotated[Region, Form()] = "nl",
) -> VacancyAnalysis:
    """Laat het taalmodel uit de vacature de eisen en de zoektermen halen: een voorstel voor scherm 3.

    Precies één van `vacancyText`, `vacancyFile` (pdf of docx, max. 5 MB) en `vacancyUrl` (een vacature op
    werkenvoornederland.nl). Met `region` `eu` komen er naast de Nederlandse ook Engelse zoektermen
    (`searchTermsEnglish`); standaard `nl`. Het antwoord (`202`) bevat het id met `status` `running`: vraag het
    voorstel op met `GET /vacancies/analyses/{id}`. Staat het taalmodel uit: `503`. De analyse verdwijnt na een
    kwartier.
    """
    ai: OpenWebUIClient = request.app.state.ai
    if ai.unavailable_reason():
        raise AppError(503, detail=AI_OFF)
    analyses: VacancyAnalyses = request.app.state.vacancy_analyses
    if analyses.running_for(user.id) >= MAX_RUNNING_PER_USER:
        raise AppError(
            429,
            title="Er lopen al twee analyses. Wacht tot er één klaar is.",
            headers={"Retry-After": "30"},
        )
    text = await read_vacancy(request, vacancy_text, vacancy_url, vacancy_file)
    work = partial(_analyze, ai, request.app.state.error_log, text, region)
    return _to_schema(analyses.create(user.id, work))


@router.get(
    "/analyses/{analysis_id}",
    response_model=VacancyAnalysis,
    summary="Status en voorstel van een analyse",
    responses={202: {"model": VacancyAnalysis, "description": "Het taalmodel is nog bezig"}},
)
async def get_analysis(analysis_id: UUID, request: Request, response: Response, user: CurrentUser) -> VacancyAnalysis:
    """Zolang het taalmodel bezig is: `202`. Daarna `200` met `status` `done` en het voorstel in `profile`, of
    `failed` met een melding in `message`. Van een ander of verlopen: `404`."""
    analyses: VacancyAnalyses = request.app.state.vacancy_analyses
    analysis = analyses.get(analysis_id, user.id)
    if analysis is None:
        raise AppError(404, detail=GONE)
    if analysis.status == "running":
        response.status_code = 202
    return _to_schema(analysis)
