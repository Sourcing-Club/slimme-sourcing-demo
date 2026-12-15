"""LinkedIn X-ray: openbare LinkedIn-profielen vinden via een zoekmachine (zoals recruitin.net).

Werkwijze van linkedin_zoeken.py. We bouwen een zoekopdracht als
    "inspecteur natuur" -intitle:"profiles" -inurl:"dir/" site:nl.linkedin.com/in
en vragen de resultaten op bij de eigen SearXNG (DuckDuckGo en Bing), Brave of Serper.
De backend bezoekt LinkedIn zelf NOOIT: we lezen alleen titel, link en fragment uit de zoekresultaten.
"""

import re
from typing import Any, Literal
from urllib.parse import quote_plus

import httpx2
from pydantic import Field, model_validator

from app.core.config import Settings
from app.schemas.vacancies import VacancyProfile
from app.services.rate_limit import ServiceLimiter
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
    minutes_text,
    request_json,
)
from app.sources.profiles import clean_url, plain_text, profile_key, split_title, strip_tags

Country = Literal[
    "nl", "be", "de", "fr", "uk", "es", "it", "pl", "pt", "ie", "dk", "se", "no", "fi", "at", "ch", "us", "ca", "all"
]
COUNTRY_LABELS: dict[str, str] = {
    "nl": "Nederland",
    "be": "België",
    "de": "Duitsland",
    "fr": "Frankrijk",
    "uk": "Verenigd Koninkrijk",
    "es": "Spanje",
    "it": "Italië",
    "pl": "Polen",
    "pt": "Portugal",
    "ie": "Ierland",
    "dk": "Denemarken",
    "se": "Zweden",
    "no": "Noorwegen",
    "fi": "Finland",
    "at": "Oostenrijk",
    "ch": "Zwitserland",
    "us": "Verenigde Staten",
    "ca": "Canada",
    "all": "Alle landen",
}

Education = Literal["any", "bachelor", "master", "doctorate"]
EDUCATION_LABELS: dict[str, str] = {
    "any": "Alle kandidaten",
    "bachelor": "Bachelor / HBO",
    "master": "Master",
    "doctorate": "Doctoraat",
}
# Dezelfde zoektermen als linkedin_zoeken.py en linkedin_xray.html.
EDUCATION_TERMS: dict[str, list[str]] = {
    "any": [],
    "bachelor": ['"bachelor"', '"BSc"', '"BA"', '"HBO"', '"WO"'],
    "master": ['"master"', '"MSc"', '"MA"', '"drs"', '"ir"'],
    "doctorate": ['"PhD"', '"doctor"', '"dr"', '"promovendus"'],
}

Provider = Literal["searxng", "brave", "serper"]
PROVIDER_NAMES: dict[str, str] = {"searxng": "SearXNG", "brave": "Brave", "serper": "Serper"}
PROVIDER_SETTINGS: dict[str, str] = {"searxng": "SEARXNG_URL", "brave": "BRAVE_API_KEY", "serper": "SERPER_API_KEY"}
ENGINE_NAMES: dict[str, str] = {"duckduckgo": "DuckDuckGo", "bing": "Bing", "mojeek": "Mojeek", "google": "Google"}

SEARXNG_NO_JSON = "SearXNG geeft geen JSON. Zet 'json' bij search.formats in searxng/settings.yml."
BRAVE_URL = "https://api.search.brave.com/res/v1/web/search"
SERPER_URL = "https://google.serper.dev/search"
# Taal per land voor SearXNG, zoals in linkedin_zoeken.py; anders 'all'.
SEARXNG_LANGUAGES: dict[str, str] = {
    "nl": "nl-NL",
    "be": "nl-BE",
    "de": "de-DE",
    "fr": "fr-FR",
    "uk": "en-GB",
    "us": "en-US",
}
# Zoekmachines geven per zoekopdracht maar een beperkt aantal pagina's (Brave: offset 0-9).
MAX_PAGES = 10
# Zoekmachines kappen een lange zoekopdracht af (Google na ongeveer 32 woorden, Brave na 50 woorden of 400 tekens).
# Vijf functietitels gaan altijd mee; meer (bij de EU) alleen zolang ze samen binnen dit aantal woorden blijven.
MIN_TITLES = 5
MAX_TITLE_WORDS = 25
# Kort: scherm 3 wacht op deze controle (GET /search-methods).
SEARXNG_HEALTH_TIMEOUT_SECONDS = 3.0


class LinkedInXrayOptions(SourceOptions):
    """Dezelfde opties als linkedin_zoeken.py (de CSV-naam valt weg: de export zit in de API)."""

    job_titles: TermList = Field(
        default_factory=list,
        title="Functietitel",
        description="Minstens één van deze titels (OF), bijv. inspecteur, toezichthouder.",
    )
    keywords: TermList = Field(
        default_factory=list,
        title="Trefwoorden of plaats",
        description="Moeten allemaal voorkomen (EN), bijv. natuur, Gelderland.",
    )
    exclude: TermList = Field(
        default_factory=list,
        title="Uitsluiten",
        description="Profielen met deze woorden overslaan, bijv. stage, student.",
    )
    companies: TermList = Field(
        default_factory=list,
        title="Werkgever",
        description="Huidige of vorige werkgever (OF), bijv. Staatsbosbeheer.",
    )
    certifications: TermList = Field(
        default_factory=list,
        title="Certificering",
        description="Bijv. BOA, Groene BOA (OF).",
    )
    education: Education = Field(
        default="any",
        title="Opleiding",
        json_schema_extra={"choiceLabels": EDUCATION_LABELS},
    )
    country: Country = Field(
        default="nl",
        title="Land",
        description="Zoek op de LinkedIn van dit land.",
        json_schema_extra={"choiceLabels": COUNTRY_LABELS},
    )
    max_results: int = Field(
        default=50,
        ge=1,
        le=200,
        title="Maximaal aantal profielen",
        description="Een zoekmachine geeft per zoekopdracht maar een beperkt aantal resultaten.",
    )
    provider: Literal["auto", "searxng", "brave", "serper"] = Field(
        default="auto",
        title="Zoekmachine",
        description="Automatisch = de eerste zoekmachine die is ingesteld.",
        json_schema_extra={"choiceLabels": {"auto": "Automatisch", **PROVIDER_NAMES}},
    )

    @model_validator(mode="after")
    def _needs_a_search_term(self) -> "LinkedInXrayOptions":
        # Het script had standaard 'inspecteur natuur'. In de API zoeken we nooit op iets dat niemand invulde.
        if not self.job_titles and not self.keywords:
            raise ValueError("Vul minstens een functietitel of een trefwoord in.")
        return self


# ---------- zoekopdracht bouwen (bouw_query in linkedin_zoeken.py) ----------


def quote(term: str) -> str:
    """'groene boa' -> '"groene boa"'. Aanhalingstekens in de term halen we weg, zodat ze altijd kloppen."""
    return '"' + term.replace('"', "").strip() + '"'


def or_group(terms: list[str]) -> str:
    quoted = [quote(term) for term in terms]
    if len(quoted) <= 1:
        return "".join(quoted)
    return "(" + " OR ".join(quoted) + ")"


def build_query(options: LinkedInXrayOptions, *, for_api: bool) -> str:
    """De X-ray-zoekopdracht. `for_api=False` geeft de vorm van recruitin.net, om zelf in Google te plakken."""
    parts: list[str] = []
    if options.job_titles:
        parts.append(or_group(options.job_titles))
    parts += [quote(term) for term in options.keywords]  # alle trefwoorden moeten voorkomen
    if options.companies:
        parts.append(or_group(options.companies))
    if options.certifications:
        parts.append(or_group(options.certifications))
    if EDUCATION_TERMS[options.education]:
        parts.append("(" + " OR ".join(EDUCATION_TERMS[options.education]) + ")")
    parts += ["-" + quote(term) for term in options.exclude]
    parts += ['-intitle:"profiles"', '-inurl:"dir/"']
    domain = "linkedin.com" if options.country == "all" else f"{options.country}.linkedin.com"
    parts.append(f"site:{domain}/in" if for_api else f"site:{domain}/in/ OR site:{domain}/pub/")
    return " ".join(parts)


def manual_search_links(options: LinkedInXrayOptions) -> dict[str, str]:
    """Links om dezelfde zoekopdracht zelf te openen, zoals het script ze toonde."""
    query = quote_plus(build_query(options, for_api=False))
    return {
        "Google": f"https://www.google.com/search?q={query}",
        "Bing": f"https://www.bing.com/search?q={query}",
    }


# ---------- resultaten verwerken (ontleed in linkedin_zoeken.py) ----------

_LOCATION = re.compile(r"(?:Locatie|Location|Standort|Lieu)\s*:\s*([^·|\n]+?)(?:\s*·|\s*\||\n|$)")


def parse_result(title: str, url: str, snippet: str) -> Profile:
    """'Jan Jansen - Inspecteur - NVWA | LinkedIn' -> naam, functie en bedrijf; de locatie uit het fragment."""
    name, job_title, company = split_title(title)
    # Locatie staat vaak in het fragment: 'Locatie: Utrecht · 500+ connecties'.
    location = _LOCATION.search(strip_tags(snippet))
    return Profile(
        profile_url=clean_url(url),
        name=name,
        job_title=job_title,
        company=company,
        location=location.group(1).strip() if location else "",
        snippet=plain_text(snippet),
    )


Hit = tuple[str, str, str]  # titel, link, fragment


def _profiles(hits: list[Hit], max_results: int) -> list[Profile]:
    """Alleen persoonlijke profielen, elk één keer, en niet meer dan gevraagd."""
    profiles: list[Profile] = []
    seen: set[str] = set()
    for title, url, snippet in hits:
        key = profile_key(url)
        if key is None or key in seen:
            continue  # bedrijfspagina, vacature, bericht, of al gezien
        seen.add(key)
        profiles.append(parse_result(title, url, snippet))
        if len(profiles) >= max_results:
            break
    return profiles


def _enough(hits: list[Hit], max_results: int) -> bool:
    return len({key for _, url, _ in hits if (key := profile_key(url))}) >= max_results


def engine_warning(engine: str, reason: object) -> str:
    """Melding als één zoekmachine van SearXNG niet werkte. Bij een blokkade helpt alleen wachten (geen CAPTCHA's
    oplossen: SearXNG zet de zoekmachine dan zelf een tijd op pauze)."""
    name = ENGINE_NAMES.get(engine, engine)
    text = str(reason).lower()
    # Specifieke redenen eerst; 'suspended' is de algemene status die SearXNG ervoor zet.
    for english, dutch in (
        ("captcha", "vraagt om een CAPTCHA"),
        ("too many requests", "te veel verzoeken"),
        ("access denied", "toegang geweigerd"),
        ("suspended", "tijdelijk geblokkeerd"),
    ):
        if english in text:
            return f"Zoekmachine {name} werkte niet ({dutch}). Probeer het over een uur opnieuw."
    if "timeout" in text:
        return f"Zoekmachine {name} werkte niet (reageerde niet op tijd)."
    return f"Zoekmachine {name} werkte niet (fout bij de zoekmachine)."


async def _searxng_down_reason(context: SearchContext) -> str | None:
    """SearXNG heeft /healthz: dat kost geen zoekopdracht bij DuckDuckGo of Bing."""
    url = f"{(context.settings.searxng_url or '').rstrip('/')}/healthz"
    try:
        response = await context.http.get(url, timeout=SEARXNG_HEALTH_TIMEOUT_SECONDS)
    except httpx2.TimeoutException:
        return "SearXNG reageerde niet op tijd."
    except httpx2.TransportError:
        return "Kan SearXNG niet bereiken. Draait de container?"
    if response.status_code != 200:
        return f"SearXNG gaf een fout (HTTP {response.status_code})."
    return None


# ---------- de bron ----------


class LinkedInXraySource(Source):
    id = "linkedin-xray"
    name = "LinkedIn (via zoekmachine)"
    description = (
        "Openbare LinkedIn-profielen, gevonden via een zoekmachine (X-ray). De backend bezoekt LinkedIn zelf niet."
    )
    options_model = LinkedInXrayOptions

    def configured_providers(self, settings: Settings) -> list[Provider]:
        """De zoekmachines die aan staan (XRAY_PROVIDERS) én zijn ingesteld, in volgorde van voorkeur."""
        configured = {
            "searxng": settings.searxng_url,
            "brave": settings.brave_api_key,
            "serper": settings.serper_api_key,
        }
        return [provider for provider in settings.xray_providers if configured[provider]]

    def unavailable_reason(self, settings: Settings) -> str | None:
        if self.configured_providers(settings):
            return None
        return "Er is geen zoekmachine ingesteld (SEARXNG_URL ontbreekt). Vraag de beheerder."

    async def down_reason(self, context: SearchContext) -> str | None:
        """Ingesteld, de zoekmachine is niet dicht na een blokkade, en de eigen SearXNG antwoordt.

        Brave en Serper vragen we niets: elk verzoek kost tegoed. Of DuckDuckGo en Bing werken, merken we pas bij een
        zoekopdracht; geven ze allebei niets, dan gaat de bron dicht en is hij hier ook 'down'.
        """
        settings = context.settings
        if reason := self.unavailable_reason(settings):
            return reason
        # Met 'automatisch' (zo zoekt scherm 3) gebruikt de bron altijd de eerste zoekmachine die is ingesteld.
        provider = self.configured_providers(settings)[0]
        if reason := closed_reason(context.limiters.get(provider), PROVIDER_NAMES[provider]):
            return reason
        if provider == "searxng":
            return await _searxng_down_reason(context)
        return None

    def options_for_vacancy(self, vacancy: VacancyProfile, region: str) -> LinkedInXrayOptions:
        # Zoals kandidaten_bulk.py: alle zoektermen (OF). Geen eisen erbij: een zoekmachine ziet maar een stukje van
        # het profiel, dus elke extra term maakt de zoekopdracht veel smaller.
        # Nederland = nl.linkedin.com, EU = alle landen.
        titles: list[str] = []
        words = 0
        for term in vacancy.terms_for(region):
            words += len(term.split())
            if len(titles) >= MIN_TITLES and words > MAX_TITLE_WORDS:
                break
            titles.append(term)
        return LinkedInXrayOptions(job_titles=titles, country="nl" if region == "nl" else "all")

    def cache_scope(self, options: LinkedInXrayOptions, settings: Settings) -> str:
        provider = self._provider(options, settings)
        return f"searxng:{settings.searxng_engines}" if provider == "searxng" else provider

    async def search(self, options: LinkedInXrayOptions, context: SearchContext) -> SourceResult:
        provider = self._provider(options, context.settings)
        limiter = context.limiters.get(provider)
        ensure_open(limiter, PROVIDER_NAMES[provider])

        query = build_query(options, for_api=True)
        if provider == "searxng":
            hits, warnings = await self._fetch_searxng(query, options, context, limiter)
        elif provider == "brave":
            hits, warnings = await self._fetch_brave(query, options, context, limiter)
        else:
            hits, warnings = await self._fetch_serper(query, options, context, limiter)
        return SourceResult(
            profiles=_profiles(hits, options.max_results),
            query=query,
            provider=provider,
            warnings=warnings,
            links=manual_search_links(options),
        )

    def _provider(self, options: LinkedInXrayOptions, settings: Settings) -> Provider:
        available = self.configured_providers(settings)
        if options.provider == "auto":
            if not available:
                raise SourceError(SourceErrorKind.NOT_CONFIGURED, self.unavailable_reason(settings) or "")
            return available[0]
        if options.provider not in available:
            raise SourceError(
                SourceErrorKind.NOT_CONFIGURED,
                f"{PROVIDER_NAMES[options.provider]} is niet ingesteld of staat uit. Vraag de beheerder.",
            )
        return options.provider

    async def _fetch_searxng(
        self, query: str, options: LinkedInXrayOptions, context: SearchContext, limiter: ServiceLimiter
    ) -> tuple[list[Hit], list[str]]:
        """Eigen SearXNG. Rustig aan (3 s per pagina, services/rate_limit.py): DuckDuckGo en Bing blokkeren snel."""
        settings = context.settings
        engines = [engine.strip() for engine in settings.searxng_engines.split(",") if engine.strip()]
        hits: list[Hit] = []
        seen_urls: set[str] = set()
        warnings: list[str] = []
        unresponsive: set[str] = set()
        for page in range(1, MAX_PAGES + 1):
            request = context.http.build_request(
                "GET",
                f"{(settings.searxng_url or '').rstrip('/')}/search",
                params={
                    "q": query,
                    "format": "json",
                    "pageno": page,
                    "engines": ",".join(engines),
                    "language": SEARXNG_LANGUAGES.get(options.country, "all"),
                },
                headers={"Accept": "application/json"},
            )
            data = await self._get_json(request, "searxng", context, limiter)
            for engine, reason in data.get("unresponsive_engines") or []:
                if engine not in unresponsive:
                    unresponsive.add(engine)
                    warnings.append(engine_warning(engine, reason))
            new = 0
            for item in data.get("results") or []:
                url = item.get("url") or ""
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    hits.append((item.get("title") or "", url, item.get("content") or ""))
                    new += 1
            if not new or _enough(hits, options.max_results):
                break

        if not hits and engines and unresponsive >= set(engines):
            # Alle zoekmachines weigeren: waarschijnlijk geblokkeerd. Even niet meer aandringen.
            limiter.block(settings.source_cooldown_minutes * 60)
            names = " en ".join(ENGINE_NAMES.get(engine, engine) for engine in engines)
            raise SourceError(
                SourceErrorKind.RATE_LIMITED,
                f"{names} gaven geen resultaten (mogelijk tijdelijk geblokkeerd). "
                f"De bron staat {minutes_text(settings.source_cooldown_minutes * 60)} uit.",
            )
        return hits, warnings

    async def _fetch_brave(
        self, query: str, options: LinkedInXrayOptions, context: SearchContext, limiter: ServiceLimiter
    ) -> tuple[list[Hit], list[str]]:
        """Brave Search API: max. 20 per pagina, offset 0-9 (zoals linkedin_zoeken.py; nog niet live getest)."""
        key = context.settings.brave_api_key.get_secret_value() if context.settings.brave_api_key else ""
        hits: list[Hit] = []
        for offset in range(MAX_PAGES):
            params: dict[str, Any] = {"q": query, "count": 20, "offset": offset}
            if options.country != "all":
                params["country"] = "GB" if options.country == "uk" else options.country.upper()
            request = context.http.build_request(
                "GET", BRAVE_URL, params=params, headers={"Accept": "application/json", "X-Subscription-Token": key}
            )
            data = await self._get_json(request, "brave", context, limiter)
            items = (data.get("web") or {}).get("results") or []
            if not items:
                break
            hits += [(item.get("title") or "", item.get("url") or "", item.get("description") or "") for item in items]
            more = (data.get("query") or {}).get("more_results_available", True)
            if _enough(hits, options.max_results) or not more:
                break
        return hits, []

    async def _fetch_serper(
        self, query: str, options: LinkedInXrayOptions, context: SearchContext, limiter: ServiceLimiter
    ) -> tuple[list[Hit], list[str]]:
        """Serper (Google-resultaten via een API): 10 per pagina (zoals linkedin_zoeken.py; nog niet live getest)."""
        key = context.settings.serper_api_key.get_secret_value() if context.settings.serper_api_key else ""
        hits: list[Hit] = []
        for page in range(1, MAX_PAGES + 1):
            body: dict[str, Any] = {"q": query, "num": 10, "page": page, "hl": "nl"}
            if options.country != "all":
                body["gl"] = "gb" if options.country == "uk" else options.country
            request = context.http.build_request("POST", SERPER_URL, json=body, headers={"X-API-KEY": key})
            data = await self._get_json(request, "serper", context, limiter)
            items = data.get("organic") or []
            if not items:
                break
            hits += [(item.get("title") or "", item.get("link") or "", item.get("snippet") or "") for item in items]
            if _enough(hits, options.max_results):
                break
        return hits, []

    async def _get_json(
        self, request: httpx2.Request, provider: Provider, context: SearchContext, limiter: ServiceLimiter
    ) -> dict[str, Any]:
        """Verstuurt het verzoek; de foutmeldingen staan in request_json (app/sources/base.py)."""
        if provider == "searxng":
            return await request_json(
                request,
                context,
                limiter,
                label="SearXNG",
                unreachable_hint=" Draait de container?",
                messages={403: (SourceErrorKind.BAD_RESPONSE, SEARXNG_NO_JSON)},
            )
        return await request_json(
            request, context, limiter, label=PROVIDER_NAMES[provider], key_setting=PROVIDER_SETTINGS[provider]
        )
