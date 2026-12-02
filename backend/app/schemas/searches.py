"""Zoekopdrachten, in de vorm die de frontend verwacht (scherm 2, 3 en 4; docs/backend-contract.md 4 en 5)."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field

from app.schemas.base import ApiModel
from app.schemas.vacancies import VacancyProfile

# Dezelfde namen als `ProgressStatus` in de frontend: bezig, klaar of fout.
SearchStatus = Literal["running", "done", "failed"]
# Nederland, of de hele EU (mensen die voor de baan naar Nederland kunnen verhuizen).
Region = Literal["nl", "eu"]
# Het beoordelen van de kandidaten: staat uit, is bezig, is klaar, of lukte niet (dan kandidaten zonder beoordeling).
MatchStatus = Literal["off", "running", "done", "failed"]


class SearchSummary(ApiModel):
    """Eén zoekopdracht in het overzicht (scherm 2)."""

    id: UUID
    vacancy_title: str
    region: Region
    status: SearchStatus
    candidate_count: int
    created_at: datetime
    # Na deze datum verwijdert de backend de zoekopdracht (max. 30 dagen, AOE §5.2).
    expires_at: datetime


class SourceProgress(ApiModel):
    """Status van één zoekmethode binnen de zoekopdracht (scherm 4), zoals `SourceProgress` in de frontend."""

    # Het id uit GET /search-methods, bijv. 'linkedin-xray' (net als `methodIds` bij POST /searches).
    method_id: str
    # Naam voor de gebruiker, bijv. 'LinkedIn (via zoekmachine)'.
    name: str
    status: SearchStatus
    candidate_count: int
    # Nederlandse uitleg bij een fout of waarschuwing, zonder persoonsgegevens. Zonder melding ontbreekt het veld
    # (in de frontend optioneel).
    message: str | None = Field(default=None, exclude_if=lambda value: value is None)


class Search(SearchSummary):
    """Status en voortgang van één zoekopdracht (scherm 4). Zolang hij loopt, antwoordt de backend met 202."""

    sources: list[SourceProgress]
    # Zolang de kandidaten beoordeeld worden, is `status` nog 'running' (202).
    match_status: MatchStatus = "off"
    # Extra: het zoekprofiel waarop gezocht is (functie, eisen), zodat de recruiter ziet waarop de bronnen zochten.
    # Leeg bij een zoekopdracht van vóór 13-11-2026.
    criteria: VacancyProfile | None = None


class CreatedSearch(ApiModel):
    """Antwoord van POST /searches (202 Accepted). Daarna vraagt de frontend GET /searches/{id} op."""

    id: UUID
