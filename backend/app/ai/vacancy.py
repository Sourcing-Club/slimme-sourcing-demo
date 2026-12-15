"""Van vacature naar zoekprofiel met het lokale taalmodel (besluit 9; featurekaart #167).

Eén service voor elke invoer (tekst, bestand of link): het taalmodel haalt de eisen en de zoektermen uit de tekst.
Er zijn geen vaste regels meer als terugval: staat het taalmodel uit of mislukt het, dan is dat een fout. Voorlopig
wordt er meteen mee gezocht (POST /searches); de controle door de recruiter op scherm 3 komt later.

De vacature staat tussen <vacancy>-tekens en het antwoord moet JSON zijn volgens een vast schema. In de log komen
alleen het model, de duur en aantallen.
"""

import asyncio
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.ai.openwebui import AiError, AiErrorKind, ChatResult, OpenWebUIClient
from app.schemas.base import ApiModel
from app.schemas.searches import Region
from app.schemas.vacancies import (
    MAX_REQUIREMENTS,
    MAX_SEARCH_TERMS,
    EducationLevel,
    RequirementKind,
    VacancyProfile,
    VacancyRequirement,
    unique_terms,
)

logger = logging.getLogger(__name__)

# De versie zit in de bestandsnaam. Een nieuwe prompt = een nieuw bestand, zodat we versies kunnen vergelijken.
PROMPT_VERSION = "vacancy_profile_v3"


def _prompt(region: Region) -> str:
    """De prompt voor deze regio. Alleen het stuk over de zoektermen verschilt: bij de EU ook Engelse."""
    folder = Path(__file__).parent / "prompts"
    terms = (folder / f"{PROMPT_VERSION}_terms_{region}.md").read_text(encoding="utf-8").strip()
    return (folder / f"{PROMPT_VERSION}.md").read_text(encoding="utf-8").strip().replace("{{SEARCH_TERMS}}", terms)


SYSTEM_PROMPTS: dict[Region, str] = {"nl": _prompt("nl"), "eu": _prompt("eu")}

# Een hele pagina van werkenvoornederland.nl past erin (ongeveer 20.000 tekens).
MAX_INPUT_CHARS = 24_000
MAX_OUTPUT_TOKENS = 2000
MAX_TITLE = 200
MAX_TERM = 100
MAX_TERM_WORDS = 6
MAX_LABEL = 300


class AiRequirement(ApiModel):
    label: str
    kind: RequirementKind
    must_have: bool


class AiVacancyProfile(ApiModel):
    """Wat we het model vragen. Bewust zonder grenzen op lengte: die passen we zelf toe, na het antwoord."""

    vacancy_title: str
    search_terms: list[str]
    # Alleen gevraagd bij de EU. Laat het model ze weg, dan gaat de analyse gewoon door.
    search_terms_english: list[str] = []
    requirements: list[AiRequirement]
    education_level: EducationLevel | None


def _schema(region: Region) -> dict[str, Any]:
    schema = AiVacancyProfile.model_json_schema(by_alias=True)
    if region == "eu":
        schema["required"].append("searchTermsEnglish")
    else:
        del schema["properties"]["searchTermsEnglish"]
    return schema


AI_SCHEMAS: dict[Region, dict[str, Any]] = {"nl": _schema("nl"), "eu": _schema("eu")}


@dataclass(frozen=True)
class AiOutcome:
    profile: VacancyProfile
    # Model en promptversie, bijv. 'ministral-3:3b · vacancy_profile_v3'.
    model_version: str


def model_input(text: str) -> str:
    """Wat naar het taalmodel gaat: de tekst zonder lege regels en dubbele spaties, ingekort tot MAX_INPUT_CHARS."""
    lines = (" ".join(line.split()) for line in text.splitlines())
    return "\n".join(line for line in lines if line)[:MAX_INPUT_CHARS]


def _one_line(value: str, limit: int) -> str:
    value = " ".join(value.split())
    if len(value) > limit:
        value = value[: limit - 1].rsplit(" ", 1)[0] + "…"
    return value


def _usable_terms(values: list[str]) -> list[str]:
    """Zonder dubbelen en zonder termen die te kort of te lang zijn om op te zoeken."""
    return [term for term in unique_terms(values) if 2 <= len(term) <= MAX_TERM and len(term.split()) <= MAX_TERM_WORDS]


def to_profile(proposal: AiVacancyProfile) -> VacancyProfile:
    """Het antwoord van het model als zoekprofiel: getrimd, zonder dubbelen en binnen de grenzen.

    Gooit AiError als er geen bruikbare zoekterm of geen enkele eis in staat.
    """
    terms = _usable_terms(proposal.search_terms)[:MAX_SEARCH_TERMS]
    # Een Engelse term die al bij de Nederlandse staat, voegt niets toe.
    english = unique_terms([*terms, *_usable_terms(proposal.search_terms_english)])[len(terms) :]
    requirements: list[VacancyRequirement] = []
    seen: set[str] = set()
    for item in proposal.requirements:
        label = _one_line(item.label, MAX_LABEL)
        if label and label.casefold() not in seen:
            seen.add(label.casefold())
            requirements.append(VacancyRequirement(label=label, kind=item.kind, must_have=item.must_have))
    if not terms:
        raise AiError(AiErrorKind.BAD_RESPONSE, "Het taalmodel vond geen functietitel om op te zoeken.")
    if not requirements:
        raise AiError(AiErrorKind.BAD_RESPONSE, "Het taalmodel vond geen eisen in de vacature.")
    return VacancyProfile(
        vacancy_title=_one_line(proposal.vacancy_title, MAX_TITLE) or terms[0],
        search_terms=terms,
        search_terms_english=english[:MAX_SEARCH_TERMS],
        requirements=requirements[:MAX_REQUIREMENTS],
        education_level=proposal.education_level,
    )


async def ask_model(ai: OpenWebUIClient, text: str, region: Region = "nl") -> tuple[ChatResult, AiVacancyProfile]:
    """Eén vraag aan het model. Gooit AiError als het niet lukt of als het antwoord niet de afgesproken vorm heeft."""
    try:
        # Ook het wachten op een eerdere analyse telt mee (het model doet er één tegelijk).
        async with asyncio.timeout(ai.timeout_seconds * 2):
            result = await ai.chat_json(
                system=SYSTEM_PROMPTS[region],
                user=f"<vacancy>\n{model_input(text)}\n</vacancy>",
                schema=AI_SCHEMAS[region],
                max_tokens=MAX_OUTPUT_TOKENS,
            )
    except TimeoutError:
        raise AiError(
            AiErrorKind.TIMEOUT, "Het taalmodel is te druk: de analyse wachtte te lang op haar beurt."
        ) from None
    try:
        return result, AiVacancyProfile.model_validate(result.data)
    except ValidationError:
        raise AiError(
            AiErrorKind.BAD_RESPONSE, "Het antwoord van het taalmodel had niet de afgesproken vorm."
        ) from None


async def analyze_vacancy(ai: OpenWebUIClient, text: str, region: Region = "nl") -> AiOutcome:
    """Het zoekprofiel van een vacature: zoektermen (de beste eerst; bij de EU ook Engelse) en eisen.

    Gooit AiError als het niet lukt.
    """
    try:
        result, proposal = await ask_model(ai, text, region)
        profile = to_profile(proposal)
    except AiError as exc:
        logger.warning(
            "Taalmodel gaf geen zoekprofiel",
            extra={
                "fields": {
                    "event": "ai.vacancy_profile",
                    "outcome": "failed",
                    "errorKind": exc.kind,
                    "model": ai.model,
                    "promptVersion": PROMPT_VERSION,
                }
            },
        )
        raise
    # Alleen model, duur en aantallen: geen tekst uit de vacature of uit het antwoord.
    logger.info(
        "Zoekprofiel van het taalmodel",
        extra={
            "fields": {
                "event": "ai.vacancy_profile",
                "outcome": "used",
                "model": result.model,
                "promptVersion": PROMPT_VERSION,
                "durationMs": result.duration_ms,
                "promptTokens": result.prompt_tokens,
                "outputTokens": result.output_tokens,
                "inputChars": min(len(text), MAX_INPUT_CHARS),
                "region": region,
                "searchTermCount": len(profile.search_terms),
                "englishTermCount": len(profile.search_terms_english),
                "requirementCount": len(profile.requirements),
            }
        },
    )
    return AiOutcome(profile=profile, model_version=f"{result.model} · {PROMPT_VERSION}")
