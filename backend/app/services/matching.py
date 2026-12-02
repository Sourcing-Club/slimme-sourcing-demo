"""Kandidaten beoordelen op de eisen uit het zoekprofiel (matching).

Na het samenvoegen en opslaan krijgt een `Matcher` de kandidaten van één zoekopdracht. Hij ziet alleen
beroepsgegevens: geen naam, geen woonplaats en geen links. Zo gaat er niets naar het beslismodel dat het niet nodig
heeft, en telt de woonplaats niet mee. De matcher slaat zelf niets op; dat doet de zoekopdracht.

Er is nu alleen `NullMatcher`, die niemand beoordeelt: de AI-velden van een kandidaat blijven leeg, zoals voorheen.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol

from app.schemas.candidates import RequirementStatus
from app.schemas.vacancies import VacancyProfile


@dataclass(frozen=True)
class CandidateForMatching:
    """Wat de matcher van een kandidaat ziet: alleen beroepsgegevens."""

    candidate_id: uuid.UUID
    job_title: str
    company: str
    # Tekst van de bron, bijv. het fragment uit de zoekmachine.
    profile_text: str
    # Overige gegevens van de bron met een Nederlands label, bijv. {"Opleiding": "..."}.
    details: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class RequirementMatch:
    """De beoordeling van één eis uit het zoekprofiel bij één kandidaat."""

    label: str
    must_have: bool
    status: RequirementStatus
    # Hoe zeker de matcher is, van 0 tot 1.
    confidence: float


@dataclass(frozen=True)
class MatchResult:
    candidate_id: uuid.UUID
    requirements: list[RequirementMatch]


class Matcher(Protocol):
    """Beoordeelt kandidaten op de eisen uit het zoekprofiel.

    Mag een fout gooien. De zoekopdracht blijft dan bruikbaar: de recruiter ziet de kandidaten zonder beoordeling.
    """

    async def match(self, vacancy: VacancyProfile, candidates: Sequence[CandidateForMatching]) -> list[MatchResult]: ...


class NullMatcher:
    """Beoordeelt niemand: de AI-velden van een kandidaat blijven leeg."""

    async def match(self, vacancy: VacancyProfile, candidates: Sequence[CandidateForMatching]) -> list[MatchResult]:
        return []
