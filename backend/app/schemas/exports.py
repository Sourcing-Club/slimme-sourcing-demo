"""Export van goedgekeurde kandidaten (scherm 7, branch feat/160-beoordelen van Joran, #163)."""

from datetime import datetime
from uuid import UUID

from app.schemas.base import ApiModel
from app.schemas.candidates import Decision, Requirement, SourceRef


class ExportCandidate(ApiModel):
    """Precies de velden van `ExportCandidate` in de frontend: niet meer gegevens dan het Word-bestand nodig heeft."""

    id: UUID
    name: str
    headline: str
    country: str
    # Leeg: deze backend geeft geen geschiktheidsscore (besluit 1).
    score: int | None = None
    explanation: str | None = None
    requirements: list[Requirement] = []
    sources: list[SourceRef]
    decision: Decision


class ExportData(ApiModel):
    """Antwoord van GET /searches/{id}/export: alleen data, de frontend maakt er het Word-bestand van."""

    search_id: UUID
    vacancy_title: str
    generated_at: datetime
    candidates: list[ExportCandidate]
