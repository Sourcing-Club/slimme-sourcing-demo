"""Exa: openbare profielen zoeken in gewone taal (categorie 'people').

Werkwijze van exa_zoeken.py, gecontroleerd met de documentatie van Exa (docs.exa.ai/reference/search, 06-11-2026).
Anders dan bij X-ray beschrijf je in gewone taal wie je zoekt. Exa geeft per persoon ook werkervaring en opleiding.

Exa is een Amerikaanse AI-zoekmachine. Hij staat daarom standaard uit (ENABLED_SOURCES) tot de privacy officer
akkoord geeft (#165). De zoekopdracht gaat naar Exa: zet er geen namen in.
"""

import logging
from typing import Any, Literal

from pydantic import Field

from app.core.config import Settings
from app.schemas.vacancies import VacancyProfile
from app.sources.base import (
    Profile,
    SearchContext,
    Source,
    SourceError,
    SourceErrorKind,
    SourceOptions,
    SourceResult,
    TermList,
    closed_reason,
    ensure_open,
    request_json,
)
from app.sources.profiles import EARLIER_ROLES, EDUCATION, clean_url, plain_text, split_title, url_key

logger = logging.getLogger(__name__)

EXA_URL = "https://api.exa.ai/search"
# Diep zoeken kan lang duren; het script wachtte ook 120 seconden.
EXA_TIMEOUT_SECONDS = 120.0
SNIPPET_LENGTH = 600

SearchType = Literal["lite", "auto", "deep"]
SEARCH_TYPE_LABELS: dict[str, str] = {
    "lite": "Snel en goedkoop",
    "auto": "Standaard",
    "deep": "Grondiger, maar duurder",
}

Country = Literal[
    "NL", "BE", "DE", "FR", "GB", "ES", "IT", "PL", "PT", "IE", "DK", "SE", "NO", "FI", "AT", "CH", "US", "CA", "all"
]
COUNTRY_LABELS: dict[str, str] = {
    "NL": "Nederland",
    "BE": "België",
    "DE": "Duitsland",
    "FR": "Frankrijk",
    "GB": "Verenigd Koninkrijk",
    "ES": "Spanje",
    "IT": "Italië",
    "PL": "Polen",
    "PT": "Portugal",
    "IE": "Ierland",
    "DK": "Denemarken",
    "SE": "Zweden",
    "NO": "Noorwegen",
    "FI": "Finland",
    "AT": "Oostenrijk",
    "CH": "Zwitserland",
    "US": "Verenigde Staten",
    "CA": "Canada",
    "all": "Alle landen",
}

# Foutmeldingen van Exa zoals gedocumenteerd: 401 = sleutel ongeldig, 402 = tegoed of budget op,
# 403 = functie uit of team geblokkeerd, 400 = ongeldige instellingen.
EXA_MESSAGES: dict[int, tuple[SourceErrorKind, str]] = {
    400: (SourceErrorKind.BAD_RESPONSE, "Exa accepteert deze zoekinstellingen niet."),
    402: (
        SourceErrorKind.QUOTA_EXHAUSTED,
        "Het Exa-tegoed is op of het budget is bereikt. Kijk op dashboard.exa.ai.",
    ),
    403: (
        SourceErrorKind.AUTH_FAILED,
        "Exa staat dit niet toe voor dit account (functie uit of team geblokkeerd).",
    ),
}


class ExaOptions(SourceOptions):
    """Dezelfde opties als exa_zoeken.py (de CSV-naam valt weg: de export zit in de API)."""

    query: str = Field(
        min_length=3,
        max_length=500,
        title="Wie zoek je?",
        description="Beschrijf de persoon, niet de vacature, bijv. 'inspecteur natuur die werkt bij een provincie'. "
        "Noem geen namen.",
    )
    max_results: int = Field(default=25, ge=1, le=100, title="Maximaal aantal profielen")
    country: Country = Field(
        default="NL",
        title="Land",
        description="Land waarop Exa de resultaten richt.",
        json_schema_extra={"choiceLabels": COUNTRY_LABELS},
    )
    search_type: SearchType = Field(
        default="auto",
        title="Zoekdiepte",
        json_schema_extra={"choiceLabels": SEARCH_TYPE_LABELS},
    )
    linkedin_only: bool = Field(default=False, title="Alleen LinkedIn-profielen")
    not_at: TermList = Field(
        default_factory=list,
        title="Niet bij",
        description="Sla mensen over die nu hier werken, bijv. NVWA.",
    )


def _period(dates: dict[str, Any] | None) -> str:
    """{'from': '2019-03-01', 'to': None} -> '2019-03 - heden'."""
    start, end = (dates or {}).get("from") or "", (dates or {}).get("to") or ""
    if not start and not end:
        return ""
    return f"{start[:7]} - {end[:7] or 'heden'}"


def _and_list(items: list[str]) -> str:
    """['a', 'b', 'c'] -> 'a, b en c'."""
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " en " + items[-1]


def to_profile(item: dict[str, Any]) -> Profile:
    """Eén resultaat van Exa -> profiel. Zoals naar_rij() in exa_zoeken.py."""
    name, job_title, company = split_title(item.get("title"))
    location, since, education = "", "", ""
    earlier: list[str] = []
    person = next((e for e in item.get("entities") or [] if (e or {}).get("type") == "person"), None)
    if person:
        properties = person.get("properties") or {}
        name = properties.get("name") or name
        location = properties.get("location") or ""
        work = [entry for entry in properties.get("workHistory") or [] if entry]
        # Huidige baan = de eerste zonder einddatum, anders de eerste in de lijst.
        current = next((entry for entry in work if not (entry.get("dates") or {}).get("to")), work[0] if work else None)
        if current:
            job_title = current.get("title") or job_title
            company = (current.get("company") or {}).get("name") or company
            since = _period(current.get("dates"))
        for entry in work:
            company_name = (entry.get("company") or {}).get("name")
            if entry is not current and company_name:
                earlier.append(f"{entry.get('title') or '?'} bij {company_name}")
        studies = []
        for entry in properties.get("educationHistory") or []:
            institution = ((entry or {}).get("institution") or {}).get("name") or ""
            degree = (entry or {}).get("degree") or ""
            if institution or degree:
                studies.append(", ".join(part for part in (degree, institution) if part))
        education = " | ".join(studies[:3])

    details = {
        label: value
        for label, value in (("Sinds", since), (EDUCATION, education), (EARLIER_ROLES, " | ".join(earlier[:4])))
        if value
    }
    return Profile(
        profile_url=clean_url(item.get("url")),
        name=name,
        job_title=job_title,
        company=company,
        location=location,
        snippet=plain_text(" ".join(item.get("highlights") or []))[:SNIPPET_LENGTH],
        details=details,
    )


class ExaSource(Source):
    id = "exa"
    name = "Exa (zoeken in gewone taal)"
    description = (
        "AI-zoekmachine met openbare profielen (vooral LinkedIn), met werkervaring en opleiding. "
        "Amerikaanse dienst; elke zoekopdracht kost tegoed."
    )
    options_model = ExaOptions

    def unavailable_reason(self, settings: Settings) -> str | None:
        if settings.exa_key is None:
            return "Er is geen sleutel voor Exa ingesteld (EXA_KEY ontbreekt). Vraag de beheerder."
        return None

    async def down_reason(self, context: SearchContext) -> str | None:
        # Elk verzoek naar Exa kost tegoed. Daarom alleen: ingesteld, en niet dicht na een blokkade.
        return self.unavailable_reason(context.settings) or closed_reason(context.limiters.get("exa"), "Exa")

    def options_for_vacancy(self, vacancy: VacancyProfile, region: str) -> ExaOptions:
        # Zoals kandidaten_bulk.py: "{functie} die werkt in Nederland", aangevuld met het niveau en certificaten uit de
        # harde eisen. Exa zoekt op betekenis: extra uitleg helpt bij het ordenen, zonder iemand uit te sluiten.
        # Voor de EU zonder landfilter.
        place = "Nederland" if region == "nl" else "Europa"
        titles = " of ".join(dict.fromkeys([vacancy.job_title, *vacancy.alternative_titles[:1]]))
        extras = [f"{vacancy.education_level}-niveau"] if vacancy.education_level else []
        extras += vacancy.keywords[:2]
        query = f"{titles} die werkt in {place}" + (f", met {_and_list(extras)}" if extras else "")
        return ExaOptions(query=query[:500], country="NL" if region == "nl" else "all")

    async def search(self, options: ExaOptions, context: SearchContext) -> SourceResult:
        if context.settings.exa_key is None:
            raise SourceError(SourceErrorKind.NOT_CONFIGURED, self.unavailable_reason(context.settings) or "")
        limiter = context.limiters.get("exa")
        ensure_open(limiter, "Exa")

        body: dict[str, Any] = {
            "query": options.query,
            "type": options.search_type,
            "category": "people",
            "numResults": options.max_results,
            "contents": {"highlights": {"maxCharacters": SNIPPET_LENGTH}},
        }
        if options.country != "all":
            body["userLocation"] = options.country
        if options.linkedin_only:
            body["includeDomains"] = ["linkedin.com"]
        request = context.http.build_request(
            "POST",
            EXA_URL,
            json=body,
            headers={"x-api-key": context.settings.exa_key.get_secret_value()},
            timeout=EXA_TIMEOUT_SECONDS,
        )
        data = await request_json(request, context, limiter, label="Exa", key_setting="EXA_KEY", messages=EXA_MESSAGES)

        # Exa adviseert zijn meldingen alleen te loggen. Code en pad bevatten geen persoonsgegevens.
        for warning in data.get("warnings") or []:
            if isinstance(warning, dict):
                logger.info(
                    "Melding van Exa",
                    extra={
                        "fields": {
                            "event": "source.exa_warning",
                            "code": warning.get("code"),
                            "path": warning.get("path"),
                        }
                    },
                )

        not_at = [term.casefold() for term in options.not_at]
        profiles: list[Profile] = []
        seen: set[str] = set()
        skipped = 0
        for item in data.get("results") or []:
            profile = to_profile(item or {})
            key = url_key(profile.profile_url)
            if not profile.profile_url or key in seen:
                continue
            seen.add(key)
            if any(term in profile.company.casefold() for term in not_at):
                skipped += 1  # werkt nu bij een organisatie uit 'niet bij'
                continue
            profiles.append(profile)

        cost = (data.get("costDollars") or {}).get("total")
        return SourceResult(
            profiles=profiles,
            query=options.query,
            provider="exa",
            skipped=skipped,
            cost_usd=float(cost) if isinstance(cost, int | float) else None,
        )
