"""Kandidaten, in de vorm die de frontend verwacht (scherm 5 en 6, branch feat/160-beoordelen).

De beoordeling op de eisen (`score`, `explanation`, `requirements`, `matchGroup`) komt van de matcher
(services/matching.py). Staat die uit of lukte het beoordelen niet, dan zijn die velden leeg. `summary` en `mailDraft`
maakt de backend (nog) niet.
"""

from typing import Literal
from uuid import UUID

from pydantic import ConfigDict, Field, model_validator

from app.schemas.base import ApiModel

# Een afgewezen kandidaat wordt direct verwijderd; 'rejected' zie je alleen in het antwoord op dat besluit.
Decision = Literal["open", "approved", "rejected"]
RequirementStatus = Literal["met", "partial", "unknown", "not_met"]
# De groep op scherm 5: voorgesteld (alle harde eisen gehaald), weinig informatie (een harde eis is onbekend of maar
# deels gehaald) of haalt een harde eis niet. Niemand valt weg: de recruiter kan elke groep openen.
MatchGroup = Literal["proposed", "little_info", "fails_requirement"]


class SourceRef(ApiModel):
    """Waar de kandidaat is gevonden: elke bewering is herleidbaar naar een bron (AOE §2.2)."""

    id: UUID
    # Het id van de zoekmethode, bijv. 'linkedin-xray' (zelfde lijst als GET /search-methods).
    method_id: str
    # Wat de recruiter ziet, bijv. 'LinkedIn-profiel'.
    label: str
    # Komt van buiten: de frontend toont alleen https-links (SourceLink).
    url: str


class Requirement(ApiModel):
    """Een eis uit het zoekprofiel met de beoordeling van de matcher (AI: in de interface met AI-label)."""

    id: str
    label: str
    # True bij een harde eis, False bij een pré.
    must_have: bool
    status: RequirementStatus
    explanation: str
    source_id: str | None = None


class Candidate(ApiModel):
    id: UUID
    search_id: UUID
    name: str
    # Openbaar e-mailadres uit de bron (bijv. ORCID). Leeg als de bron er geen gaf.
    email: str = ""
    # Functie en werkgever, bijv. 'Inspecteur natuur bij Provincie Voorbeeld'.
    headline: str
    country: str
    location: str
    # Percentage gehaalde harde eisen (0–100). Leeg zonder beoordeling.
    score: int | None = None
    match_group: MatchGroup | None = None
    explanation: str | None = None
    summary: str | None = None
    requirements: list[Requirement] = []
    decision: Decision
    # Tekst van de bron, ongewijzigd: altijd als platte tekst tonen (SafeText).
    profile_text: str
    # Overige gegevens van de bron met een Nederlands label, bijv. {"Opleiding": "..."}.
    details: dict[str, str]
    sources: list[SourceRef]
    mail_draft: str | None = None
    mail_draft_edited_by_user: bool = False


class CandidateUpdate(ApiModel):
    """Body van PATCH /candidates/{id}: een besluit, een (aangepaste) mailtekst, of allebei."""

    model_config = ConfigDict(extra="forbid")

    decision: Literal["approved", "rejected"] | None = None
    mail_draft: str | None = Field(default=None, max_length=20000)

    @model_validator(mode="after")
    def _something_to_change(self) -> "CandidateUpdate":
        if self.decision is None and self.mail_draft is None:
            raise ValueError("Geef een besluit of een mailtekst mee.")
        return self
