"""Basis voor bronnen: elke API waar kandidaten vandaan komen.

Een nieuwe bron toevoegen
1. Maak een bestand in sourcing/bronnen/, bijvoorbeeld mijnbron.py.
2. Schrijf een subklasse van Bron met @registreer erboven.
3. Vul id, label, kort, uitleg, api_hosts in en schrijf zoek().
4. Importeer het bestand in sourcing/bronnen/__init__.py.
De frontend toont de bron daarna vanzelf (via /api/bronnen).

zoek(plan) is een generator: yield per kandidaat een dict met (zoveel mogelijk van)
    slug, bron_url, naam, headline, stad, land, over, ervaring, opleiding,
    vaardigheden, talen, open_voor_werk, email
`plan` is het zoekplan van de vacature (zie ai.zoekplan): functietitels,
trefwoorden, onderzoeksonderwerpen, github, web, ...
De job slaat elke kandidaat op, voegt dubbelingen tussen bronnen samen en
laat ze meteen beoordelen. bron_type wordt automatisch het label van de bron.

Elke bron draait in een eigen thread. HTTP gaat via self.get()/self.post():
alleen hosts uit api_hosts, eigen pauze per bron, wachten bij 429/rate limit.
Verder via self.job: job.log(), job.check_stop(), job.landen (ISO-codes),
job.max_per_bron.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Iterator

import httpx

if TYPE_CHECKING:
    from sourcing.scraper import ScrapeJob

_REGISTER: dict[str, type[Bron]] = {}


class Gestopt(Exception):
    """De gebruiker heeft de zoekopdracht gestopt. Bronnen moeten deze doorlaten."""


class Overgeslagen(Exception):
    """De bron past niet bij deze vacature (bv. geen onderzoeksfunctie)."""


def registreer(cls: type[Bron]) -> type[Bron]:
    if cls.id in _REGISTER:
        raise ValueError(f"Bron-id '{cls.id}' bestaat al")
    _REGISTER[cls.id] = cls
    return cls


def alle() -> dict[str, type[Bron]]:
    return dict(_REGISTER)


def haal(bron_id: str) -> type[Bron]:
    if bron_id not in _REGISTER:
        raise KeyError(f"Onbekende bron: {bron_id}")
    return _REGISTER[bron_id]


class Bron:
    id: str = ""
    label: str = ""          # komt in kandidaten.bron_type
    kort: str = ""           # korte naam voor filters en lijsten
    uitleg: str = ""         # één regel voor de frontend
    website: str = ""
    api_hosts: set[str] = set()   # de enige hosts die deze bron mag benaderen
    standaard_aan: bool = True
    # Voor de mail (AVG art. 14: vertel waar je iemands gegevens vond).
    gevonden_via: str = "een openbaar profiel"
    min_vertraging: float = 0.15  # seconden tussen verzoeken van deze bron

    def __init__(self, job: ScrapeJob):
        self.job = job
        self.vertraging = self.min_vertraging
        self.laatste = 0.0
        self.client = httpx.Client(headers={"User-Agent": job.user_agent}, follow_redirects=True, timeout=30)

    @classmethod
    def status(cls) -> tuple[bool, str | None]:
        """(beschikbaar, melding). Bijvoorbeeld: geen API-sleutel ingesteld."""
        return True, None

    @classmethod
    def info(cls) -> dict:
        ok, melding = cls.status()
        return {"id": cls.id, "label": cls.label, "kort": cls.kort, "uitleg": cls.uitleg, "website": cls.website,
                "standaard_aan": cls.standaard_aan and ok, "beschikbaar": ok, "melding": melding,
                "api_hosts": sorted(cls.api_hosts)}

    def zoek(self, plan: dict) -> Iterator[dict]:
        raise NotImplementedError

    def get(self, url: str, **kw) -> httpx.Response:
        return self.job.verzoek(self, "GET", url, **kw)

    def post(self, url: str, **kw) -> httpx.Response:
        return self.job.verzoek(self, "POST", url, **kw)

    def log(self, niveau: str, bericht: str, **kw) -> None:
        self.job.log(niveau, f"{self.kort}: {bericht}", **kw)

    def sluit(self) -> None:
        self.client.close()
