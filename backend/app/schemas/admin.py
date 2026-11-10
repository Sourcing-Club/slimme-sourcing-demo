"""Scherm 8, alleen voor de beheerder (docs/backend-contract.md endpoint 8, 9 en 10). Zonder kandidaatgegevens."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from app.schemas.base import ApiModel


class ModelQualityWeek(ApiModel):
    """De besluiten van recruiters in één ISO-week."""

    # Bijv. '2026-W46', in Nederlandse tijd.
    week: str
    reviewed_count: int
    approved_count: int
    # Leeg: deze backend gebruikt geen AI-model en geeft geen score (besluit 1).
    average_score: float | None = None
    model_version: str | None = None


class ErrorLogEntry(ApiModel):
    id: UUID
    occurred_at: datetime
    # Kort en zonder persoonsgegevens. De frontend toont het als platte tekst.
    message: str
    # Hetzelfde id als in de JSON-log (en in de problem+json-fout, als de gebruiker er een kreeg).
    correlation_id: str
    # Extra: het id van de zoekmethode, als de fout bij een bron hoort (zoals `methodId` elders).
    method_id: str | None = None


class ExportLogEntry(ApiModel):
    id: UUID
    exported_at: datetime
    # De medewerker die exporteerde, niet de kandidaat.
    user_email: str
    search_id: UUID
    vacancy_title: str
    candidate_count: int
    # Extra: 'json' (scherm 7, Word-bestand) of 'csv'.
    format: Literal["json", "csv"]
