"""Wat de backend uit een vacature haalt: het zoekprofiel (scherm 3).

Over de vacature, niet over personen. De recruiter controleert het voorstel voordat de zoekopdracht start
(featurekaart scherm 3); tot die stap er is, zoekt POST /searches meteen op het voorstel.
"""

from typing import Annotated, Literal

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
    # Andere namen voor dezelfde functie, bijv. 'Toezichthouder natuur'. Vullen de regels (nog) niet.
    alternative_titles: Annotated[list[Term], Field(max_length=5)] = []
    # Certificaten uit de harde eisen, bijv. 'BOA'.
    keywords: Annotated[list[Term], Field(max_length=5)] = []
    requirements: Annotated[list[VacancyRequirement], Field(max_length=20)] = []
    education_level: EducationLevel | None = None


class VacancyAnalysis(VacancyProfile):
    """Antwoord van POST /vacancies/analyze: een voorstel."""

    # True als een taalmodel het voorstel maakte: dan een AI-label op scherm 3. Met de regels altijd False.
    ai_generated: bool = False
