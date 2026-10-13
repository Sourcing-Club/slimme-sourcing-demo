"""Bron: ORCID. Openbare profielen van onderzoekers en professionals (open API).

Mensen maken hun ORCID-profiel zelf aan en kiezen zelf wat openbaar is.
We zoeken via de 'expanded search' op functietitels, trefwoorden en
onderwerpen, halen het openbare record op en houden alleen mensen met een
huidige werkgever in een van de gekozen landen.

Dataminimalisatie: we slaan geen e-mailadressen op.
"""
from __future__ import annotations

import time
from typing import Iterator

from sourcing import landen
from sourcing.bronnen.basis import Bron, Overgeslagen, registreer

ORCID = "https://pub.orcid.org/v3.0"
# De zoek-API geeft per zoekvraag hooguit de eerste 10.000 resultaten.
MAX_START = 10_000


def _jaar(datum: dict | None) -> int | None:
    waarde = ((datum or {}).get("year") or {}).get("value")
    return int(waarde) if waarde and str(waarde).isdigit() else None


def _samenvattingen(act: dict, sectie: str, sleutel: str) -> list[dict]:
    groepen = (act.get(sectie) or {}).get("affiliation-group") or []
    return [s[sleutel] for g in groepen for s in g.get("summaries", []) if sleutel in s]


def profiel_uit_record(record: dict) -> dict:
    """Haalt naam, loopbaan, opleiding, trefwoorden en land uit een ORCID-record."""
    persoon = record.get("person") or {}
    n = persoon.get("name") or {}
    voornaam = ((n.get("given-names") or {}).get("value") or "").strip()
    achternaam = ((n.get("family-name") or {}).get("value") or "").strip()
    act = record.get("activities-summary") or {}
    ervaring, opleiding, stad, land = [], [], None, None
    for s in _samenvattingen(act, "employments", "employment-summary"):
        org = s.get("organization") or {}
        ervaring.append({
            "titel": s.get("role-title") or "Medewerker",
            "bedrijf": " – ".join(x for x in (org.get("name"), s.get("department-name")) if x),
            "start_jaar": _jaar(s.get("start-date")),
            "eind_jaar": _jaar(s.get("end-date")),
            "omschrijving": None,
        })
        if not land and not s.get("end-date"):
            adres = org.get("address") or {}
            stad, land = adres.get("city"), adres.get("country")
    for s in _samenvattingen(act, "educations", "education-summary"):
        opleiding.append({
            "instelling": (s.get("organization") or {}).get("name"),
            "graad": s.get("role-title") or s.get("department-name"),
            "start_jaar": _jaar(s.get("start-date")),
            "eind_jaar": _jaar(s.get("end-date")),
        })
    ervaring.sort(key=lambda e: (e["eind_jaar"] is not None, -(e["eind_jaar"] or 9999), -(e["start_jaar"] or 0)))
    return {
        "naam": f"{voornaam} {achternaam}".strip() or None,
        "bio": ((persoon.get("biography") or {}).get("content") or "").strip() or None,
        "trefwoorden": [k["content"] for k in (persoon.get("keywords") or {}).get("keyword", []) if k.get("content")],
        "ervaring": ervaring,
        "opleiding": opleiding,
        "stad": stad,
        "land": land,
    }


def haal_profiel(bron: Bron, oid: str, landen_ok: set[str] | None = None) -> dict | None:
    """Haalt een ORCID-profiel op via de kleine endpoints (het volledige /record bevat alle
    publicaties en duurt vaak 8+ seconden). Eerst de werkgevers; past het land niet, dan stoppen."""
    kop = {"accept": "application/json"}
    r = bron.get(f"{ORCID}/{oid}/employments", headers=kop)
    if r.status_code != 200:
        return None
    record = {"activities-summary": {"employments": r.json()}}
    if landen_ok is not None:
        land = profiel_uit_record(record)["land"]
        if land not in landen_ok:
            return None
    for deel, sleutel in (("person", None), ("educations", "educations")):
        r = bron.get(f"{ORCID}/{oid}/{deel}", headers=kop)
        if r.status_code == 200:
            if sleutel:
                record["activities-summary"][sleutel] = r.json()
            else:
                record["person"] = r.json()
    return profiel_uit_record(record)


def _q(termen: list[str]) -> str:
    return " OR ".join('"' + t.replace('"', "") + '"' for t in termen if t.strip())


@registreer
class OrcidBron(Bron):
    id = "orcid"
    label = "ORCID (open API)"
    kort = "ORCID"
    uitleg = "zelf aangemaakte profielen van onderzoekers en specialisten, met werkgevers en opleidingen"
    website = "https://orcid.org"
    api_hosts = {"pub.orcid.org"}
    standaard_aan = False
    gevonden_via = "uw openbare ORCID-profiel"

    def zoek(self, plan: dict) -> Iterator[dict]:
        termen = list(dict.fromkeys((plan.get("functietitels_en") or []) + (plan.get("onderzoeksonderwerpen") or [])
                                    + (plan.get("trefwoorden") or [])[:6]))
        if not termen:
            raise Overgeslagen("geen zoektermen in het zoekplan")
        toegestaan = set(self.job.landen)
        # Eerst in het hele record (gaf in de praktijk de beste kandidaten), daarna op trefwoorden die mensen zelf opgaven.
        vragen = [f"text:({_q(termen[:10])})", f"keyword:({_q(termen)})"]
        gezien: set[str] = set()
        gevonden = 0
        for vraag in vragen:
            start = 0
            while gevonden < self.job.max_per_bron:
                self.job.check_stop()
                r = self.get(f"{ORCID}/expanded-search/", params={"q": vraag, "start": start, "rows": 100},
                             headers={"accept": "application/json"})
                if r.status_code != 200:
                    raise RuntimeError(f"ORCID gaf HTTP {r.status_code}")
                data = r.json()
                rijen = data.get("expanded-result") or []
                self.log("info", f"{vraag[:60]}…: {len(rijen)} resultaten (vanaf {start}, totaal {data.get('num-found')})")
                for rij in rijen:
                    oid = rij.get("orcid-id")
                    if not oid or oid in gezien or not rij.get("family-names"):
                        continue
                    gezien.add(oid)
                    p = haal_profiel(self, oid, toegestaan)
                    if not p or not p["naam"]:
                        continue
                    gevonden += 1
                    yield self._kandidaat(oid, p)
                    if gevonden >= self.job.max_per_bron:
                        return
                if len(rijen) < 100 or start + 100 >= MAX_START:
                    break
                start += 100

    def _kandidaat(self, oid: str, p: dict) -> dict:
        huidige = next((e for e in p["ervaring"] if e["eind_jaar"] is None), None)
        headline = f"{huidige['titel']} bij {huidige['bedrijf']}" if huidige else (p["ervaring"][0]["titel"] if p["ervaring"] else "ORCID-profiel")
        over = p["bio"] or (f"Trefwoorden: {', '.join(p['trefwoorden'][:8])}." if p["trefwoorden"] else None)
        return {
            "slug": f"orcid-{oid}",
            "bron_url": f"https://orcid.org/{oid}",
            "naam": p["naam"],
            "headline": headline,
            "stad": p["stad"],
            "land": landen.naam(p["land"]),
            "over": over,
            "ervaring": p["ervaring"][:10],
            "opleiding": p["opleiding"][:5],
            "vaardigheden": [{"naam": k, "aanbevelingen": 0} for k in p["trefwoorden"][:12]],
            "talen": [],
            "open_voor_werk": 0,
            "email": None,
            "opgehaald": time.time(),
        }
