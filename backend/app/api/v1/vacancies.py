"""Vacatures (scherm 3): de tekst of het bestand van een vacature lezen en er een zoekprofiel uit halen.

POST /vacancies/analyses start een analyse en geeft meteen een voorstel van de vaste regels terug. Staat het
taalmodel aan, dan werkt dat op de achtergrond aan een beter voorstel; de frontend vraagt de status op met
GET /vacancies/analyses/{id} (AGENTS.md §5: lange taak = 202 en pollen). De recruiter controleert het voorstel en
stuurt het mee met POST /searches (`criteria`).

De vacature zelf bewaren en loggen we niet: er kan een contactpersoon in staan. Een link lezen kan nog niet.
"""

import asyncio
import logging
import time
from functools import partial
from typing import Annotated
from uuid import UUID

from fastapi import File, Form, Request, Response, UploadFile

from app.ai.openai_client import OpenAIClient
from app.ai.vacancy import refine_profile
from app.api.deps import CurrentUser
from app.api.routing import api_router
from app.core.errors import AppError, InvalidParam
from app.schemas.vacancies import VacancyAnalysis, VacancyProfile
from app.services.vacancy import VacancyTextError, analyze_text
from app.services.vacancy_analyses import MAX_RUNNING_PER_USER, Analysis, VacancyAnalyses
from app.services.vacancy_file import MAX_FILE_BYTES, PASTE_INSTEAD, VacancyFileError, read_vacancy_file

logger = logging.getLogger(__name__)

router = api_router("/vacancies", tag="vacatures")

# Een vreemde pdf kan pypdf lang bezighouden; langer laten we de gebruiker niet wachten.
READ_TIMEOUT_SECONDS = 15
ONE_OF_THREE = "Vul precies één van deze in: de tekst, een link of een bestand van de vacature."
NO_LINK_YET = "Een link kan de backend nog niet lezen. Plak de tekst van de vacature of kies een bestand."
GONE = "Deze analyse bestaat niet (meer). Start de analyse opnieuw."

VacancyText = Annotated[str | None, Form(alias="vacancyText", max_length=50_000)]
VacancyUrl = Annotated[str | None, Form(alias="vacancyUrl", max_length=2000)]
VacancyFileField = Annotated[UploadFile | None, File(alias="vacancyFile")]


def has_vacancy(text: str | None, url: str | None, file: UploadFile | None) -> bool:
    """Is er een vacature meegestuurd (tekst, link of bestand)?"""
    return bool(text or url) or _has_file(file)


def _has_file(file: UploadFile | None) -> bool:
    return file is not None and bool(file.filename or file.size)


async def read_vacancy(text: str | None, url: str | None, file: UploadFile | None) -> tuple[str, VacancyProfile]:
    """De tekst van de vacature en het zoekprofiel volgens de vaste regels, uit precies één van de drie velden.

    Een fout wordt problem+json met de naam van het veld. De tekst is alleen voor het taalmodel: niet bewaren.
    """
    given = [value for value in (text, url) if value not in (None, "")] + ([file] if _has_file(file) else [])
    if len(given) != 1:
        raise AppError(422, detail=ONE_OF_THREE)
    if url:
        raise AppError(
            422, detail=NO_LINK_YET, invalid_params=[InvalidParam(name="vacancyUrl", reason="nog niet mogelijk")]
        )
    started = time.perf_counter()
    if file is not None and _has_file(file):
        kind, content, pages = await _read_file(file)
    else:
        kind, content, pages = "text", text or "", None
    try:
        profile = analyze_text(content)
    except VacancyTextError as exc:
        raise AppError(422, detail=str(exc)) from None
    # Alleen soort en aantallen: geen tekst uit de vacature.
    logger.info(
        "Vacature gelezen",
        extra={
            "fields": {
                "event": "vacancy.analyzed",
                "input": kind,
                "pages": pages,
                "characters": len(content),
                "requirementCount": len(profile.requirements),
                "durationMs": round((time.perf_counter() - started) * 1000, 1),
            }
        },
    )
    return content, profile


async def _read_file(file: UploadFile) -> tuple[str, str, int | None]:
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
    return result.kind, result.text, result.pages


def _to_schema(analysis: Analysis) -> VacancyAnalysis:
    return VacancyAnalysis(
        id=analysis.id,
        status=analysis.status,
        profile=analysis.profile,
        ai_generated=analysis.ai_generated,
        model_version=analysis.model_version,
        message=analysis.message,
    )


@router.post(
    "/analyses",
    status_code=202,
    response_model=VacancyAnalysis,
    summary="Vacature analyseren (voorstel voor het zoekprofiel)",
)
async def start_analysis(
    request: Request,
    user: CurrentUser,
    vacancy_text: VacancyText = None,
    vacancy_url: VacancyUrl = None,
    vacancy_file: VacancyFileField = None,
) -> VacancyAnalysis:
    """Haalt uit de tekst of een bestand (pdf of docx, max. 5 MB) de functie, de eisen, het opleidingsniveau en
    certificaten: een voorstel voor scherm 3. Precies één van `vacancyText`, `vacancyUrl` en `vacancyFile`; een link
    kan nog niet (`422`).

    Het antwoord (`202`) bevat het id en alvast het voorstel van de vaste regels. Staat het taalmodel aan, dan is
    `status` nog `running`: vraag het betere voorstel op met `GET /vacancies/analyses/{id}`. De backend bewaart de
    vacature niet; de analyse zelf verdwijnt na een kwartier.
    """
    text, profile = await read_vacancy(vacancy_text, vacancy_url, vacancy_file)
    analyses: VacancyAnalyses = request.app.state.vacancy_analyses
    ai: OpenAIClient = request.app.state.ai
    if ai.unavailable_reason():
        # Het taalmodel staat uit of is niet ingesteld (dan staat `ai-model` op scherm 8 op 'down'): alleen de regels.
        return _to_schema(analyses.create(user.id, profile))
    if analyses.running_for(user.id) >= MAX_RUNNING_PER_USER:
        raise AppError(
            429,
            title="Er lopen al twee analyses. Wacht tot er één klaar is.",
            headers={"Retry-After": "30"},
        )
    refine = partial(refine_profile, ai, request.app.state.error_log, text, profile)
    return _to_schema(analyses.create(user.id, profile, refine))


@router.get(
    "/analyses/{analysis_id}",
    response_model=VacancyAnalysis,
    summary="Status en voorstel van een analyse",
    responses={202: {"model": VacancyAnalysis, "description": "Het taalmodel is nog bezig"}},
)
async def get_analysis(analysis_id: UUID, request: Request, response: Response, user: CurrentUser) -> VacancyAnalysis:
    """Zolang het taalmodel bezig is: `202` met het voorlopige voorstel. Daarna `200` met het voorstel; `aiGenerated`
    zegt of het taalmodel eraan meewerkte (dan hoort er een AI-label bij). Van een ander of verlopen: `404`."""
    analyses: VacancyAnalyses = request.app.state.vacancy_analyses
    analysis = analyses.get(analysis_id, user.id)
    if analysis is None:
        raise AppError(404, detail=GONE)
    if analysis.status == "running":
        response.status_code = 202
    return _to_schema(analysis)
