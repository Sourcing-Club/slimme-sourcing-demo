"""ORCID: onderzoekers zoeken in het open ORCID-register, met hun volledige werkervaring.

Werkwijze (info.orcid.org, API-tutorial 'Searching the ORCID registry' en 'API limits', 08-12-2026):
1. Zoeken met expanded-search: per resultaat ORCID-id, naam, openbare e-mail en instellingen. Wij vragen per keer
   200 resultaten (de documentatie noemt 200 en 1000 als maximum; 200 werkt zeker) tot `max_results` (max. 1000).
2. Per gevonden persoon één verzoek naar /record. Daarin staan alle dienstverbanden (de hele werkervaring, niet
   alleen de huidige baan), opleidingen, trefwoorden, biografie en publicaties.
3. Het land komt uit de huidige werkgever (anders uit het adres op het profiel). In de zoekindex zit geen land, dus
   we filteren pas na stap 2 op de regio van de zoekopdracht.

Het e-mailadres bewaren we (besluit Issam, 08-12-2026): de recruiter heeft het nodig om contact op te nemen. Het is
alleen het adres dat de persoon zelf openbaar heeft gezet. Het staat in `Profile.email` en nooit in `details` of
`snippet`, want die gaan naar het taalmodel (matching).

Een eigen ORCID-client (ORCID_CLIENT_ID en ORCID_CLIENT_SECRET) is niet nodig: zonder client zoeken we anoniem.
Limieten openbare API: 12 verzoeken per seconde (piek 40, daarboven 503). Per dag: anoniem 25.000 per IP-adres, met
een gratis client 100.000 per client. Een zoekopdracht van 1000 profielen kost ruim 1000 verzoeken.
"""

import asyncio
import logging
from collections.abc import Iterable
from typing import Any, Literal
from urllib.parse import quote_plus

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
from app.sources.profiles import EDUCATION, plain_text

logger = logging.getLogger(__name__)

API_URL = "https://pub.orcid.org/v3.0"
TOKEN_URL = "https://orcid.org/oauth/token"  # noqa: S105 (een adres, geen wachtwoord)
ACCEPT = "application/vnd.orcid+json"
# Dezelfde zoekopdracht zelf openen op orcid.org.
SEARCH_PAGE = "https://orcid.org/orcid-search/search?searchQuery="
PAGE_SIZE = 200
MAX_RESULTS = 1000
# Zoveel zwaarder telt een letterlijke treffer dan losse woorden (Solr-boost).
PHRASE_BOOST = 10
SNIPPET_LENGTH = 600
LABEL = "ORCID"

# Labels in `details` (Nederlands, zichtbaar voor de recruiter).
WORK_EXPERIENCE = "Werkervaring"
KEYWORDS = "Trefwoorden"
PUBLICATIONS = "Publicaties"

Region = Literal["nl", "eu", "all"]
REGION_LABELS: dict[str, str] = {
    "nl": "Alleen Nederland",
    "eu": "EU en EER",
    "all": "Alle landen",
}

# EU-landen plus de EER-landen IJsland, Liechtenstein en Noorwegen (ISO 3166-1 alpha-2, zoals ORCID ze geeft).
EU_COUNTRIES: dict[str, str] = {
    "AT": "Oostenrijk",
    "BE": "België",
    "BG": "Bulgarije",
    "CY": "Cyprus",
    "CZ": "Tsjechië",
    "DE": "Duitsland",
    "DK": "Denemarken",
    "EE": "Estland",
    "ES": "Spanje",
    "FI": "Finland",
    "FR": "Frankrijk",
    "GR": "Griekenland",
    "HR": "Kroatië",
    "HU": "Hongarije",
    "IE": "Ierland",
    "IT": "Italië",
    "LT": "Litouwen",
    "LU": "Luxemburg",
    "LV": "Letland",
    "MT": "Malta",
    "NL": "Nederland",
    "PL": "Polen",
    "PT": "Portugal",
    "RO": "Roemenië",
    "SE": "Zweden",
    "SI": "Slovenië",
    "SK": "Slowakije",
    "IS": "IJsland",
    "LI": "Liechtenstein",
    "NO": "Noorwegen",
}
OTHER_COUNTRIES: dict[str, str] = {
    "CH": "Zwitserland",
    "GB": "Verenigd Koninkrijk",
    "US": "Verenigde Staten",
    "CA": "Canada",
    "AU": "Australië",
}


class OrcidOptions(SourceOptions):
    search_terms: TermList = Field(
        min_length=1,
        title="Zoektermen",
        description="Functie of vakgebied, bijv. 'epidemiologie' of 'veterinary medicine'. ORCID zoekt in het hele "
        "profiel (ook publicaties). Engelse termen geven vaak meer resultaten. Noem geen namen.",
    )
    keywords: TermList = Field(
        default_factory=list,
        title="Moet ook als trefwoord op het profiel staan",
        description="Optioneel. Alleen profielen met minstens één van deze trefwoorden.",
    )
    region: Region = Field(
        default="nl",
        title="Waar werkt de kandidaat nu?",
        description="Volgens de huidige werkgever op het profiel. Profielen zonder bekend land vallen af.",
        json_schema_extra={"choiceLabels": REGION_LABELS},
    )
    max_results: int = Field(
        default=MAX_RESULTS,
        ge=1,
        le=MAX_RESULTS,
        title="Maximaal aantal profielen om te bekijken",
        description="Zoveel profielen haalt ORCID op, vóór het filter op land. Na het filter blijven er minder over.",
    )
    not_at: TermList = Field(
        default_factory=list,
        title="Niet bij",
        description="Sla mensen over die nu hier werken, bijv. NVWA.",
    )


# ---------- zoekvraag ----------


def _quoted(term: str) -> str:
    """Een zoekterm als letterlijke frase voor de ORCID-zoekindex (Solr): aanhalingstekens en backslash ontsnapt."""
    return '"' + term.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _loose(term: str) -> str:
    """Alle woorden van de term moeten op het profiel staan, maar niet naast elkaar. De letterlijke frase weegt
    zwaarder: ORCID zet die profielen vooraan, en dat telt omdat we er hooguit `max_results` bekijken."""
    words = [word for word in term.split() if any(char.isalnum() for char in word)]
    if len(words) < 2:
        return _quoted(term)
    return f"{_quoted(term)}^{PHRASE_BOOST} OR (" + " AND ".join(_quoted(word) for word in words) + ")"


def build_query(options: OrcidOptions) -> str:
    """'text:("a b"^10 OR ("a" AND "b") OR "c")', eventueel met 'AND keyword:(...)'. Operatoren in hoofdletters
    (ORCID-documentatie)."""
    query = "text:(" + " OR ".join(_loose(term) for term in options.search_terms) + ")"
    if options.keywords:
        query += " AND keyword:(" + " OR ".join(_quoted(term) for term in options.keywords) + ")"
    return query


# ---------- record lezen ----------


def _value(node: Any) -> str:
    """ORCID zet veel waarden in {'value': ...}. Geeft altijd tekst terug, ook als het veld ontbreekt."""
    if isinstance(node, dict):
        node = node.get("value")
    return str(node).strip() if node is not None else ""


def _date(node: Any) -> str:
    """{'year': {'value': '2019'}, 'month': {'value': '03'}} -> '2019-03'."""
    if not isinstance(node, dict):
        return ""
    year, month = _value(node.get("year")), _value(node.get("month"))
    return f"{year}-{month.zfill(2)}" if year and month else year


def _period(item: dict[str, Any]) -> str:
    start, end = _date(item.get("start-date")), _date(item.get("end-date"))
    if not start and not end:
        return ""
    return f"{start or '?'} – {end or 'heden'}"


def country_name(code: str) -> str:
    code = code.upper()
    return EU_COUNTRIES.get(code) or OTHER_COUNTRIES.get(code) or code


def _summaries(section: Any, kind: str) -> list[dict[str, Any]]:
    """Alle '<kind>-summary'-items uit een affiliation-group-sectie (employments, educations, qualifications)."""
    items: list[dict[str, Any]] = []
    for group in (section or {}).get("affiliation-group") or []:
        for summary in (group or {}).get("summaries") or []:
            item = (summary or {}).get(f"{kind}-summary")
            if isinstance(item, dict):
                items.append(item)
    return items


def _newest_first(items: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Lopende eerst, daarna op startdatum aflopend."""

    def key(item: dict[str, Any]) -> tuple[bool, str]:
        return not _date(item.get("end-date")), _date(item.get("start-date"))

    return sorted(items, key=key, reverse=True)


def _organization(item: dict[str, Any]) -> tuple[str, str, str]:
    """(naam, plaats, landcode) van de organisatie van een dienstverband of opleiding."""
    organization = item.get("organization") or {}
    address = organization.get("address") or {}
    return (
        str(organization.get("name") or "").strip(),
        str(address.get("city") or "").strip(),
        _value(address.get("country")).upper(),
    )


def _affiliation_line(item: dict[str, Any]) -> str:
    """'2019-03 – heden: Onderzoeker, Afdeling X, Universiteit Voorbeeld (Nederland)'."""
    name, _city, country = _organization(item)
    parts = [str(item.get(key) or "").strip() for key in ("role-title", "department-name")]
    what = ", ".join(part for part in (*parts, name) if part)
    if country:
        what += f" ({country_name(country)})"
    period = _period(item)
    return f"{period}: {what}" if period else what


def work_history(record: dict[str, Any]) -> list[dict[str, Any]]:
    """Alle dienstverbanden van het profiel, lopende en nieuwste eerst."""
    return _newest_first(_summaries((record.get("activities-summary") or {}).get("employments"), "employment"))


def _education(activities: dict[str, Any]) -> str:
    items = _summaries(activities.get("educations"), "education")
    items += _summaries(activities.get("qualifications"), "qualification")
    return " | ".join(_affiliation_line(item) for item in _newest_first(items)[:5])


def _publications(activities: dict[str, Any]) -> str:
    """'12 publicaties. Nieuwste: Titel (2024) | Titel (2023)'."""
    works: list[tuple[str, str]] = []
    for group in (activities.get("works") or {}).get("group") or []:
        summaries = (group or {}).get("work-summary") or []
        if summaries:
            work = summaries[0] or {}
            title = _value((work.get("title") or {}).get("title"))
            works.append((_date(work.get("publication-date")), plain_text(title)))
    if not works:
        return ""
    newest = [f"{title} ({date[:4]})" if date else title for date, title in sorted(works, reverse=True)[:3] if title]
    text = f"{len(works)} publicatie{'s' if len(works) != 1 else ''}"
    return text + (". Nieuwste: " + " | ".join(newest) if newest else "")


def _emails(*sources: Any) -> list[str]:
    """Openbare e-mailadressen, zonder dubbelen. Expanded-search geeft een lijst of één tekst."""
    found: list[str] = []
    for source in sources:
        for item in source if isinstance(source, list) else [source]:
            email = item.get("email") if isinstance(item, dict) else item
            if isinstance(email, str) and "@" in email and email.strip().lower() not in found:
                found.append(email.strip().lower())
    return found


def to_profile(item: dict[str, Any], record: dict[str, Any] | None) -> tuple[Profile, str]:
    """Eén zoekresultaat plus het record -> (profiel, landcode). Zonder record alleen naam, e-mail en link."""
    orcid = str(item.get("orcid-id") or "").strip()
    record = record or {}
    person = record.get("person") or {}
    activities = record.get("activities-summary") or {}

    name_node = person.get("name") or {}
    name = _value(name_node.get("credit-name")) or " ".join(
        part for part in (_value(name_node.get("given-names")), _value(name_node.get("family-name"))) if part
    )
    if not name:
        name = _value(item.get("credit-name")) or " ".join(
            part for part in (_value(item.get("given-names")), _value(item.get("family-names"))) if part
        )

    jobs = work_history(record)
    current = next((job for job in jobs if not _date(job.get("end-date"))), None)
    job_title, company, city, country = "", "", "", ""
    if current:
        job_title = str(current.get("role-title") or "").strip()
        company, city, country = _organization(current)
    if not country:
        addresses = (person.get("addresses") or {}).get("address") or []
        country = next((_value((a or {}).get("country")).upper() for a in addresses if (a or {}).get("country")), "")
    if not company:
        # Zonder bekend dienstverband: de instelling uit de zoekindex (zonder functie).
        company = next((str(n).strip() for n in item.get("institution-name") or [] if n), "")

    keyword_items = (person.get("keywords") or {}).get("keyword") or []
    keywords = [str((k or {}).get("content") or "").strip() for k in keyword_items]
    details = {
        label: value
        for label, value in (
            (WORK_EXPERIENCE, " | ".join(_affiliation_line(job) for job in jobs)),
            (EDUCATION, _education(activities)),
            (KEYWORDS, ", ".join(k for k in keywords if k)),
            (PUBLICATIONS, _publications(activities)),
        )
        if value
    }
    emails = _emails((person.get("emails") or {}).get("email") or [], item.get("email") or [])
    location = ", ".join(part for part in (city, country_name(country) if country else "") if part)
    profile = Profile(
        profile_url=f"https://orcid.org/{orcid}",
        name=name,
        email=emails[0] if emails else "",
        job_title=job_title,
        company=company,
        location=location,
        snippet=plain_text(_value((person.get("biography") or {}).get("content")))[:SNIPPET_LENGTH],
        details=details,
    )
    return profile, country


def in_region(country: str, region: str) -> bool:
    if region == "all":
        return True
    if region == "nl":
        return country == "NL"
    return country in EU_COUNTRIES


# ---------- bron ----------


class OrcidSource(Source):
    id = "orcid"
    name = "ORCID (onderzoekers)"
    description = (
        "Open register van onderzoekers, met werkervaring, opleiding, publicaties en soms een openbaar e-mailadres. "
        "Gratis, zonder account; we vragen per profiel het hele record op."
    )
    options_model = OrcidOptions

    def __init__(self) -> None:
        # Een ORCID-sleutel (read-public) is ongeveer 20 jaar geldig: één keer ophalen per backendproces.
        self._token: str | None = None
        self._token_lock = asyncio.Lock()

    def unavailable_reason(self, settings: Settings) -> str | None:
        # Zonder client werkt ORCID ook (anoniem, max. 25.000 verzoeken per dag). Half ingevuld is een vergissing.
        if (settings.orcid_client_id is None) != (settings.orcid_client_secret is None):
            return (
                "De ORCID-client is maar half ingesteld: vul ORCID_CLIENT_ID én ORCID_CLIENT_SECRET in, of laat ze "
                "allebei leeg. Vraag de beheerder."
            )
        return None

    async def down_reason(self, context: SearchContext) -> str | None:
        return self.unavailable_reason(context.settings) or closed_reason(context.limiters.get("orcid"), LABEL)

    def options_for_vacancy(self, vacancy: VacancyProfile, region: str) -> OrcidOptions:
        # Alle zoektermen, bij de EU ook de Engelse: ORCID-profielen zijn meestal Engels.
        return OrcidOptions(search_terms=vacancy.terms_for(region), region="nl" if region == "nl" else "eu")

    def cache_scope(self, options: OrcidOptions, settings: Settings) -> str:
        # De zoekvraag hoort in de cachesleutel: verandert build_query, dan telt een ouder antwoord niet meer.
        return build_query(options)

    async def _get_token(self, context: SearchContext) -> str | None:
        """De sleutel van onze ORCID-client, of None zonder client (dan zoeken we anoniem)."""
        settings = context.settings
        if settings.orcid_client_id is None or settings.orcid_client_secret is None:
            return None
        async with self._token_lock:
            if self._token is None:
                request = context.http.build_request(
                    "POST",
                    TOKEN_URL,
                    data={
                        "client_id": settings.orcid_client_id,
                        "client_secret": settings.orcid_client_secret.get_secret_value(),
                        "grant_type": "client_credentials",
                        "scope": "/read-public",
                    },
                    headers={"Accept": "application/json"},
                )
                data = await request_json(
                    request,
                    context,
                    context.limiters.get("orcid"),
                    label=LABEL,
                    key_setting="ORCID_CLIENT_ID en ORCID_CLIENT_SECRET",
                    messages={
                        400: (SourceErrorKind.AUTH_FAILED, "ORCID weigert de client. Controleer ORCID_CLIENT_ID."),
                    },
                )
                token = data.get("access_token")
                if not isinstance(token, str) or not token:
                    raise SourceError(SourceErrorKind.BAD_RESPONSE, "ORCID gaf geen sleutel terug.")
                self._token = token
            return self._token

    async def _get(
        self, path: str, context: SearchContext, token: str | None, params: dict[str, Any] | None = None
    ) -> Any:
        headers = {"Accept": ACCEPT}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        request = context.http.build_request("GET", f"{API_URL}/{path}", params=params, headers=headers)
        try:
            return await request_json(
                request, context, context.limiters.get("orcid"), label=LABEL, key_setting="ORCID_CLIENT_ID"
            )
        except SourceError as exc:
            if exc.kind == SourceErrorKind.AUTH_FAILED:
                self._token = None  # sleutel ingetrokken: de volgende zoekopdracht haalt een nieuwe
            raise

    async def _search_items(
        self, options: OrcidOptions, context: SearchContext, token: str | None, warnings: list[str]
    ) -> list[dict[str, Any]]:
        """Zoekresultaten in pagina's van 200, tot max_results of tot er niets meer is."""
        query = build_query(options)
        items: list[dict[str, Any]] = []
        while len(items) < options.max_results:
            rows = min(PAGE_SIZE, options.max_results - len(items))
            try:
                params = {"q": query, "start": len(items), "rows": rows}
                data = await self._get("expanded-search/", context, token, params)
            except SourceError:
                if not items:
                    raise
                warnings.append(f"ORCID stopte na {len(items)} resultaten; de rest is niet opgehaald.")
                break
            page = [entry for entry in data.get("expanded-result") or [] if isinstance(entry, dict)]
            items.extend(page)
            found = data.get("num-found")
            if len(page) < rows or (isinstance(found, int) and len(items) >= found):
                break
        return items[: options.max_results]

    async def _record(self, orcid: str, context: SearchContext, token: str | None) -> dict[str, Any] | None:
        """Het record, of None als het niet lukte (dan telt het als 'details niet opgehaald')."""
        if context.limiters.get("orcid").blocked_for() > 0:
            return None  # na een blokkade niet verder aandringen
        try:
            return await self._get(f"{orcid}/record", context, token)
        except SourceError:
            return None

    async def search(self, options: OrcidOptions, context: SearchContext) -> SourceResult:
        if reason := self.unavailable_reason(context.settings):
            raise SourceError(SourceErrorKind.NOT_CONFIGURED, reason)
        ensure_open(context.limiters.get("orcid"), LABEL)
        token = await self._get_token(context)

        warnings: list[str] = []
        items = await self._search_items(options, context, token, warnings)
        seen: set[str] = set()
        unique = []
        for item in items:
            orcid = str(item.get("orcid-id") or "").strip()
            if orcid and orcid not in seen:
                seen.add(orcid)
                unique.append(item)

        # De limiter bepaalt het tempo (max. 4 tegelijk, ±10 per seconde); hier hoeven we niet zelf te wachten.
        records = await asyncio.gather(*(self._record(item["orcid-id"], context, token) for item in unique))

        not_at = [term.casefold() for term in options.not_at]
        profiles: list[Profile] = []
        skipped = failed = 0
        for item, record in zip(unique, records, strict=True):
            if record is None:
                failed += 1
            profile, country = to_profile(item, record)
            if not in_region(country, options.region) or any(t in profile.company.casefold() for t in not_at):
                skipped += 1
                continue
            profiles.append(profile)

        if failed:
            what = "zijn overgeslagen" if options.region != "all" else "staan erin zonder werkervaring"
            warnings.append(f"Van {failed} ORCID-profielen konden we de details niet ophalen; die {what}.")
        logger.info(
            "ORCID doorzocht",
            extra={
                "fields": {
                    "event": "source.orcid_records",
                    "foundCount": len(unique),
                    "keptCount": len(profiles),
                    "failedCount": failed,
                }
            },
        )
        return SourceResult(
            profiles=profiles,
            query=build_query(options),
            provider="orcid",
            warnings=warnings,
            links={"ORCID": SEARCH_PAGE + quote_plus(" ".join(options.search_terms))},
            skipped=skipped,
        )
