"""Zoekopdrachten, in de vorm die de frontend verwacht (scherm 2, 3 en 4; docs/backend-contract.md 4 en 5)."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from app.schemas.base import ApiModel

# Dezelfde namen als `ProgressStatus` in de frontend: bezig, klaar of fout.
SearchStatus = Literal["running", "done", "failed"]
# Nederland, of de hele EU (mensen die voor de baan naar Nederland kunnen verhuizen).
Region = Literal["nl", "eu"]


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
    """Status van één zoekmethode binnen de zoekopdracht (scherm 4)."""

    # Het id uit GET /search-methods, bijv. 'linkedin-xray'.
    source: str
    status: SearchStatus
    candidate_count: int
    # Nederlandse uitleg bij een fout of waarschuwing, zonder persoonsgegevens.
    message: str | None = None


class Search(SearchSummary):
    """Status en voortgang van één zoekopdracht (scherm 4). Zolang hij loopt, antwoordt de backend met 202."""

    sources: list[SourceProgress]


class CreatedSearch(ApiModel):
    """Antwoord van POST /searches (202 Accepted). Daarna vraagt de frontend GET /searches/{id} op."""

    id: UUID
