"""Wat elke bron moet kunnen. Eén bron per bestand in app/sources/ (featurekaart backend-ai-bronnen).

Een nieuwe bron (bijv. Tavily of Linkup) maak je zo:
1. Een bestand in app/sources/ met een subklasse van `Source` en een `SourceOptions`-model met de opties.
2. De bron toevoegen aan `ALL_SOURCES` in app/sources/__init__.py.
3. Een test met verzonnen voorbeeldantwoorden (geen echte netwerkverzoeken in tests).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import StrEnum
from typing import Annotated, Any, ClassVar

import httpx2
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.core.config import Settings
from app.core.text import minutes_text
from app.schemas.base import ApiModel
from app.schemas.vacancies import VacancyProfile
from app.services.http import send_with_retry
from app.services.rate_limit import RateLimiters, ServiceLimiter


class SourceErrorKind(StrEnum):
    NOT_CONFIGURED = "not_configured"  # sleutel of adres ontbreekt, of de dienst staat uit
    AUTH_FAILED = "auth_failed"  # de dienst weigert de sleutel
    QUOTA_EXHAUSTED = "quota_exhausted"  # het tegoed is op
    RATE_LIMITED = "rate_limited"  # te veel verzoeken of tijdelijk geblokkeerd
    UNREACHABLE = "unreachable"  # niet bereikbaar of te laat
    BAD_RESPONSE = "bad_response"  # onverwacht antwoord


class SourceError(Exception):
    """Fout van een bron. De melding is Nederlands (B1), mag naar de recruiter en bevat geen persoonsgegevens."""

    def __init__(self, kind: SourceErrorKind, message: str, *, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.kind = kind
        self.message = message
        self.retry_after = retry_after


class Profile(BaseModel):
    """Eén gevonden profiel zoals de bron het geeft, vóór het samenvoegen met andere bronnen."""

    profile_url: str
    name: str = ""
    # Openbaar e-mailadres van het profiel (nu alleen ORCID). Nooit in `details` of `snippet`: die gaan naar het
    # taalmodel, en een e-mailadres mag daar niet heen (AGENTS.md, featurekaart backend-ai-bronnen).
    email: str = ""
    job_title: str = ""
    company: str = ""
    location: str = ""
    snippet: str = ""
    # Overige velden van de bron (bijv. opleiding of aantal repositories), met een Nederlands label.
    details: dict[str, str] = Field(default_factory=dict)


class SourceResult(BaseModel):
    profiles: list[Profile]
    # De zoekopdracht zoals die naar de dienst ging. Hoort bij de kandidaatgegevens: nooit loggen.
    query: str
    # Welke dienst het werk deed, bijv. 'searxng'.
    provider: str
    # Meldingen voor de recruiter (Nederlands), bijv. dat één zoekmachine niet werkte.
    warnings: list[str] = Field(default_factory=list)
    # Links om dezelfde zoekopdracht zelf te openen, bijv. {"Google": "https://..."}.
    links: dict[str, str] = Field(default_factory=dict)
    # Profielen die de bron zelf oversloeg door een filter, bijv. 'niet bij' (werkt nu bij de NVWA).
    skipped: int = 0
    cost_usd: float | None = None
    from_cache: bool = False


# Zoektermen in de opties: niet leeg, niet te lang en niet te veel (de zoekmachine moet ze aankunnen).
SearchTerm = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
TermList = Annotated[list[SearchTerm], Field(max_length=10)]


class SourceOptions(ApiModel):
    """Basis voor de opties van een bron. Elk veld krijgt een Nederlandse `title` en `description` (scherm 3)."""

    model_config = ConfigDict(extra="forbid")


@dataclass
class SearchContext:
    """Wat een bron nodig heeft om te zoeken. Gedeeld door alle gebruikers (één backendproces)."""

    settings: Settings
    http: httpx2.AsyncClient
    limiters: RateLimiters


class Source(ABC):
    id: ClassVar[str]
    name: ClassVar[str]
    description: ClassVar[str]
    options_model: ClassVar[type[SourceOptions]]

    @abstractmethod
    def unavailable_reason(self, settings: Settings) -> str | None:
        """None als de bron kan zoeken; anders een korte Nederlandse uitleg (bijv. 'sleutel ontbreekt')."""

    @abstractmethod
    def options_for_vacancy(self, vacancy: VacancyProfile, region: str) -> SourceOptions:
        """Opties voor een zoekopdracht van scherm 3: het zoekprofiel van de vacature (functie, eisen) en de regio
        ('nl' of 'eu'). Elke bron vertaalt dat naar zijn eigen opties, zoals kandidaten_bulk.py dat per bron deed."""

    @abstractmethod
    async def search(self, options: Any, context: SearchContext) -> SourceResult:
        """Zoekt met de gegeven opties. Gooit `SourceError` met een nette melding als het niet lukt."""

    def cache_scope(self, options: Any, settings: Settings) -> str:
        """Wat naast de opties bepaalt welk antwoord je krijgt (bijv. de zoekmachine). Hoort in de cachesleutel."""
        return ""

    async def down_reason(self, context: SearchContext) -> str | None:
        """None als de bron nu kan zoeken; anders een korte Nederlandse uitleg (`state` bij GET /search-methods).

        Mag nooit tegoed kosten: een betaalde dienst vragen we hier niets. Standaard: is de bron ingesteld?
        """
        return self.unavailable_reason(context.settings)


def closed_reason(limiter: ServiceLimiter, label: str) -> str | None:
    """Waarom de dienst nog dicht is na een blokkade, of None als hij open is."""
    if (wait := limiter.blocked_for()) > 0:
        return f"{label} is tijdelijk dicht na een blokkade. Probeer het over {minutes_text(wait)} opnieuw."
    return None


def ensure_open(limiter: ServiceLimiter, label: str) -> None:
    """Gooit een SourceError als de dienst na een blokkade nog dicht is, zonder verzoek naar de dienst."""
    if message := closed_reason(limiter, label):
        raise SourceError(SourceErrorKind.RATE_LIMITED, message, retry_after=limiter.blocked_for())


async def request_json(
    request: httpx2.Request,
    context: SearchContext,
    limiter: ServiceLimiter,
    *,
    label: str,
    key_setting: str | None = None,
    unreachable_hint: str = "",
    messages: dict[int, tuple[SourceErrorKind, str]] | None = None,
) -> dict[str, Any]:
    """Verstuurt het verzoek binnen de limiet van de dienst en maakt van elke fout een nette Nederlandse melding.

    `messages` geeft per HTTP-status een eigen melding, die voor de standaardmelding gaat.
    """
    try:
        response = await send_with_retry(context.http, limiter, request)
    except httpx2.TimeoutException:
        raise SourceError(SourceErrorKind.UNREACHABLE, f"{label} reageerde niet op tijd.") from None
    except httpx2.TransportError:
        raise SourceError(SourceErrorKind.UNREACHABLE, f"Kan {label} niet bereiken.{unreachable_hint}") from None

    status = response.status_code
    if messages and status in messages:
        kind, message = messages[status]
        raise SourceError(kind, message)
    if status == 429:
        # Ook na opnieuw proberen te veel verzoeken: de dienst een tijd dicht, zodat we niet blijven aandringen.
        cooldown = context.settings.source_cooldown_minutes * 60
        limiter.block(cooldown)
        raise SourceError(
            SourceErrorKind.RATE_LIMITED,
            f"{label} meldt te veel zoekopdrachten. De bron staat {minutes_text(cooldown)} uit.",
            retry_after=cooldown,
        )
    if status in (401, 403):
        check = f" Controleer {key_setting}." if key_setting else ""
        raise SourceError(SourceErrorKind.AUTH_FAILED, f"{label} weigert de sleutel.{check}")
    if status == 402:
        raise SourceError(SourceErrorKind.QUOTA_EXHAUSTED, f"Het tegoed bij {label} is op.")
    if status == 503:
        raise SourceError(
            SourceErrorKind.UNREACHABLE, f"{label} is tijdelijk niet beschikbaar. Probeer het later opnieuw."
        )
    if status >= 400:
        raise SourceError(SourceErrorKind.BAD_RESPONSE, f"{label} gaf een fout (HTTP {status}).")
    try:
        data = response.json()
    except ValueError:
        data = None
    if not isinstance(data, dict):
        raise SourceError(SourceErrorKind.BAD_RESPONSE, f"{label} gaf een onverwacht antwoord.")
    return data
