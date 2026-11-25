"""Wat de backend uit een vacature haalt: het zoekprofiel (scherm 3).

Over de vacature, niet over personen. De recruiter controleert het voorstel voordat de zoekopdracht start
(featurekaart scherm 3) en stuurt het daarna mee met POST /searches (`criteria`). Zonder die stap zoekt
POST /searches op het voorstel van de vaste regels.
"""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, StringConstraints

from app.schemas.base import ApiModel

RequirementKind = Literal["education", "experience", "certification", "skill", "other"]
EducationLevel = Literal["mbo", "hbo", "wo"]
Term = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class VacancyRequirement(ApiModel):
    """Eén eis uit de vacature, bijv. 'Je hebt een hbo-opleiding Bos- en natuurbeheer'."""

    label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    # education = opleiding, experience = ervaring, certification = certificaat of bevoegdheid (bijv. BOA).
    kind: RequirementKind
    # False bij een pré ('bij voorkeur', 'is een pluspunt').
    must_have: bool = True


class VacancyProfile(ApiModel):
    """Het zoekprofiel: waarop de bronnen zoeken (en wat de recruiter op scherm 3 controleert)."""

    # Titel voor het overzicht (scherm 2), bijv. 'Inspecteur natuur (36 uur)'.
    vacancy_title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    # De functie waarop de bronnen zoeken, bijv. 'Inspecteur natuur'.
    job_title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
    # Andere namen voor dezelfde functie, bijv. 'Toezichthouder natuur' of de Engelse titel. Die komen van het
    # taalmodel of van de recruiter; de vaste regels vullen dit niet.
    alternative_titles: Annotated[list[Term], Field(max_length=5)] = []
    # Certificaten uit de harde eisen, bijv. 'BOA'.
    keywords: Annotated[list[Term], Field(max_length=5)] = []
    requirements: Annotated[list[VacancyRequirement], Field(max_length=20)] = []
    education_level: EducationLevel | None = None


class VacancyAnalysis(ApiModel):
    """Antwoord van POST /vacancies/analyses en GET /vacancies/analyses/{id}: een voorstel voor het zoekprofiel."""

    id: UUID
    # running = het taalmodel is nog bezig; `profile` is dan het voorlopige voorstel van de vaste regels.
    status: Literal["running", "done"]
    profile: VacancyProfile
    # True als een taalmodel aan het voorstel meewerkte: dan een AI-label op scherm 3.
    ai_generated: bool = False
    # Model en promptversie, bijv. 'ministral-3:3b · vacancy_profile_v1'. Leeg zonder taalmodel.
    model_version: str | None = None
    # Uitleg voor de recruiter, bijv. dat het taalmodel nu geen voorstel kon maken.
    message: str | None = None
