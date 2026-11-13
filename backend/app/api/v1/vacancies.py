"""Vacatures (scherm 3): de tekst of het bestand van een vacature lezen en er een zoekprofiel uit halen.

POST /vacancies/analyze geeft het voorstel terug, zodat de recruiter het kan controleren (featurekaart scherm 3).
POST /searches gebruikt dezelfde stappen (`vacancy_from_input`). De vacature zelf bewaren en loggen we niet: er kan
een contactpersoon in staan. Een link lezen kan nog niet.
"""

import asyncio
import logging
import time
from typing import Annotated

from fastapi import File, Form, UploadFile

from app.api.routing import api_router
from app.core.errors import AppError, InvalidParam
from app.schemas.vacancies import VacancyAnalysis, VacancyProfile
from app.services.vacancy import VacancyTextError, analyze_text
from app.services.vacancy_file import MAX_FILE_BYTES, PASTE_INSTEAD, VacancyFileError, read_vacancy_file

logger = logging.getLogger(__name__)

router = api_router("/vacancies", tag="vacatures")

# Een vreemde pdf kan pypdf lang bezighouden; langer laten we de gebruiker niet wachten.
READ_TIMEOUT_SECONDS = 15
ONE_OF_THREE = "Vul precies één van deze in: de tekst, een link of een bestand van de vacature."
NO_LINK_YET = "Een link kan de backend nog niet lezen. Plak de tekst van de vacature of kies een bestand."

VacancyText = Annotated[str | None, Form(alias="vacancyText", max_length=50_000)]
VacancyUrl = Annotated[str | None, Form(alias="vacancyUrl", max_length=2000)]
VacancyFileField = Annotated[UploadFile | None, File(alias="vacancyFile")]


async def vacancy_from_input(text: str | None, url: str | None, file: UploadFile | None) -> VacancyProfile:
    """Het zoekprofiel uit precies één van de drie velden. Een fout wordt problem+json met de naam van het veld."""
    has_file = file is not None and bool(file.filename or file.size)
    given = [value for value in (text, url) if value not in (None, "")] + ([file] if has_file else [])
    if len(given) != 1:
        raise AppError(422, detail=ONE_OF_THREE)
    if url:
        raise AppError(
            422, detail=NO_LINK_YET, invalid_params=[InvalidParam(name="vacancyUrl", reason="nog niet mogelijk")]
        )
    started = time.perf_counter()
    if has_file and file is not None:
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
    return profile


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


@router.post("/analyze", response_model=VacancyAnalysis, summary="Vacature analyseren (voorstel)")
async def analyze_vacancy(
    vacancy_text: VacancyText = None,
    vacancy_url: VacancyUrl = None,
    vacancy_file: VacancyFileField = None,
) -> VacancyAnalysis:
    """Uit de tekst of een bestand (pdf of docx, max. 5 MB) de functie, de eisen, het opleidingsniveau en
    certificaten halen: een voorstel voor scherm 3. De backend bewaart niets. Precies één van `vacancyText`,
    `vacancyUrl` en `vacancyFile`; een link kan nog niet (`422`)."""
    profile = await vacancy_from_input(vacancy_text, vacancy_url, vacancy_file)
    return VacancyAnalysis(**profile.model_dump())
