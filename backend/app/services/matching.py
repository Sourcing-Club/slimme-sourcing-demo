"""Kandidaten beoordelen op de eisen uit het zoekprofiel (matching).

Na het samenvoegen en opslaan krijgt een `Matcher` de kandidaten van één zoekopdracht. Hij ziet alleen
beroepsgegevens: geen naam, geen woonplaats en geen links. Zo gaat er niets naar het beslismodel dat het niet nodig
heeft, en telt de woonplaats niet mee. De matcher slaat zelf niets op; dat doet de zoekopdracht.

Uit de beoordeling per eis volgen hier de groep op scherm 5, de score en de uitleg. Die regels hangen niet af van het
model. De matcher is Kev (app/ai/kev.py) als KEV_URL is ingesteld, anders `NullMatcher`, die niemand beoordeelt: de
matching staat dan uit (matchStatus 'off').
"""

import math
import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol

from app.schemas.candidates import MatchGroup, RequirementStatus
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

    Mag een fout gooien of te lang duren. De zoekopdracht blijft dan bruikbaar: de recruiter ziet de kandidaten zonder
    beoordeling.
    """

    # Welk model beoordeelt, bijv. 'kev-4b'. None: er wordt niet beoordeeld (matching staat uit).
    model_version: str | None

    async def match(self, vacancy: VacancyProfile, candidates: Sequence[CandidateForMatching]) -> list[MatchResult]: ...


class NullMatcher:
    """Beoordeelt niemand: de matching staat uit en de AI-velden van een kandidaat blijven leeg."""

    model_version: str | None = None

    async def match(self, vacancy: VacancyProfile, candidates: Sequence[CandidateForMatching]) -> list[MatchResult]:
        return []


def match_group(requirements: Sequence[RequirementMatch]) -> MatchGroup | None:
    """De groep op scherm 5. Een harde eis die maar deels gehaald is, telt als onbekend: de recruiter kijkt het na."""
    if not requirements:
        return None
    hard = [requirement.status for requirement in requirements if requirement.must_have]
    if "not_met" in hard:
        return "fails_requirement"
    if any(status != "met" for status in hard):
        return "little_info"
    return "proposed"


def match_score(requirements: Sequence[RequirementMatch]) -> int | None:
    """Percentage gehaalde harde eisen (0–100); een eis die deels gehaald is, telt half. Zonder harde eisen: het
    percentage van alle eisen. Afgerond naar boven bij precies een half (12,5 wordt 13)."""
    counted = [requirement for requirement in requirements if requirement.must_have] or list(requirements)
    if not counted:
        return None
    points = sum(_SCORE_POINTS.get(requirement.status, 0.0) for requirement in counted)
    return math.floor(100 * points / len(counted) + 0.5)


def requirement_explanation(requirement: RequirementMatch) -> str:
    """Korte uitleg bij één eis, bijv. 'Volgens de beoordeling wel (82% zeker).'"""
    if requirement.status == "unknown":
        return "Niet te zeggen uit het profiel."
    answer = {"met": "wel", "partial": "deels", "not_met": "niet"}[requirement.status]
    return f"Volgens de beoordeling {answer} ({round(requirement.confidence * 100)}% zeker)."


def candidate_explanation(requirements: Sequence[RequirementMatch]) -> str | None:
    """Samenvatting van de beoordeling, bijv. '2 van 3 harde eisen gehaald, 1 onbekend.'"""
    if not requirements:
        return None
    hard = [requirement for requirement in requirements if requirement.must_have]
    if not hard:
        met = sum(requirement.status == "met" for requirement in requirements)
        return f"Geen harde eisen. {met} van {len(requirements)} pluspunten gehaald."
    counts = {status: sum(requirement.status == status for requirement in hard) for status in _STATUS_WORDS}
    parts = [f"{counts['met']} van {len(hard)} harde eisen gehaald"]
    parts += [
        f"{counts[status]} {word}" for status, word in _STATUS_WORDS.items() if status != "met" and counts[status]
    ]
    return ", ".join(parts) + "."


# Punten per status voor de score. Onbekend en niet gehaald tellen niet.
_SCORE_POINTS: dict[str, float] = {"met": 1.0, "partial": 0.5}

_STATUS_WORDS: dict[str, str] = {"met": "gehaald", "partial": "deels", "unknown": "onbekend", "not_met": "niet gehaald"}
