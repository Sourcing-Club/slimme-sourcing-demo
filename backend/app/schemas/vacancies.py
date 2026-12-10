"""Wat de backend uit een vacature haalt: het zoekprofiel (scherm 3).

Over de vacature, niet over personen. Het taalmodel maakt het profiel (app/ai/vacancy.py); POST /searches zoekt er
meteen mee en bewaart het bij de zoekopdracht (`criteria`). Controle door de recruiter komt later.
"""

from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import Field, StringConstraints, model_validator

from app.schemas.base import ApiModel

RequirementKind = Literal["education", "experience", "certification", "skill", "other"]
EducationLevel = Literal["mbo", "hbo", "wo"]
Term = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]

MAX_SEARCH_TERMS = 5
MAX_REQUIREMENTS = 20


class VacancyRequirement(ApiModel):
    """Eén eis uit de vacature, bijv. 'Je hebt een hbo-opleiding Bos- en natuurbeheer'."""

    label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    # education = opleiding, experience = ervaring, certification = certificaat of bevoegdheid (bijv. BOA).
    kind: RequirementKind
    # False bij een pré ('bij voorkeur', 'is een pluspunt').
    must_have: bool = True


class VacancyProfile(ApiModel):
    """Het zoekprofiel: waarop de bronnen zoeken en waarop de matching kandidaten beoordeelt."""

    # Titel voor het overzicht (scherm 2), bijv. 'Inspecteur natuur (36 uur)'.
    vacancy_title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    # Zoektermen, de beste eerst: [0] is de functietitel zoals mensen die op hun profiel zetten, daarna andere namen
    # voor dezelfde functie (ook de Engelse). Een bron kiest zelf of hij alleen [0] gebruikt of meer.
    search_terms: Annotated[list[Term], Field(min_length=1, max_length=MAX_SEARCH_TERMS)]
    # De eisen: daarop beoordeelt de matching een kandidaat.
    requirements: Annotated[list[VacancyRequirement], Field(max_length=MAX_REQUIREMENTS)] = []
    education_level: EducationLevel | None = None

    @model_validator(mode="before")
    @classmethod
    def _from_old_shape(cls, data: Any) -> Any:
        """Zoekopdrachten van vóór de zoektermen bewaarden `jobTitle` en `alternativeTitles`: die worden zoektermen."""
        if not isinstance(data, dict) or "searchTerms" in data or "search_terms" in data:
            return data
        old = [data.get("jobTitle") or data.get("job_title"), *(data.get("alternativeTitles") or [])]
        terms = [term for term in old if isinstance(term, str) and term.strip()]
        return {**data, "searchTerms": terms} if terms else data


class VacancyAnalysis(ApiModel):
    """Antwoord van POST /vacancies/analyses en GET /vacancies/analyses/{id}."""

    id: UUID
    # running = het taalmodel is bezig; done = `profile` staat klaar; failed = zie `message`.
    status: Literal["running", "done", "failed"]
    profile: VacancyProfile | None = None
    # Model en promptversie, bijv. 'ministral-3:3b · vacancy_profile_v2'.
    model_version: str | None = None
    # Uitleg voor de recruiter als de analyse mislukte.
    message: str | None = None
