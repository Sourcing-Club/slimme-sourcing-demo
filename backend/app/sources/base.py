"""Wat elke bron moet kunnen. Eén bron per bestand in app/sources/ (featurekaart backend-ai-bronnen).

Een nieuwe bron (bijv. Tavily of Linkup) maak je zo:
1. Een bestand in app/sources/ met een subklasse van `Source` en een `SourceOptions`-model met de opties.
2. De bron toevoegen aan `ALL_SOURCES` in app/sources/__init__.py.
3. Een test met verzonnen voorbeeldantwoorden (geen echte netwerkverzoeken in tests).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, ClassVar

import httpx2
from pydantic import BaseModel, ConfigDict, Field

from app.core.config import Settings
from app.schemas.base import ApiModel
from app.services.rate_limit import RateLimiters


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
    cost_usd: float | None = None
    from_cache: bool = False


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
    async def search(self, options: Any, context: SearchContext) -> SourceResult:
        """Zoekt met de gegeven opties. Gooit `SourceError` met een nette melding als het niet lukt."""

    def cache_scope(self, options: Any, settings: Settings) -> str:
        """Wat naast de opties bepaalt welk antwoord je krijgt (bijv. de zoekmachine). Hoort in de cachesleutel."""
        return ""
