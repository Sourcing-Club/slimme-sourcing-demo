"""Bron: openbare LinkedIn-profielen via een zoekmachine-API ("X-ray search").

We bezoeken LinkedIn zelf NIET. We stellen een zoekmachine een vraag als
    site:linkedin.com/in ("lekarz weterynarii" OR "veterinary inspector")
en lezen alleen de titel, link en het fragment uit de zoekresultaten.
Uit de titel ("Naam – Functie – Werkgever | LinkedIn") halen we naam en
functie, uit het subdomein (pl.linkedin.com) het land.

Aanbieders (één sleutel is genoeg, zie config):
- serper: Google-resultaten, beste dekking (serper.dev)
- brave:  eigen index (brave.com/search/api)
- linkup: Frans bedrijf, EU (linkup.so)
"""
from __future__ import annotations

import re
from typing import Iterator
from urllib.parse import urlparse

import config
from sourcing import landen
from sourcing.bronnen.basis import Bron, Overgeslagen, registreer

AANBIEDERS = {
    "serper": ("SERPER_API_KEY", "google.serper.dev"),
    "brave": ("BRAVE_API_KEY", "api.search.brave.com"),
    "linkup": ("LINKUP_API_KEY", "api.linkup.so"),
}
# Pagina's van 10 resultaten per zoekvraag; verder dan 10 geeft een zoekmachine zelden nog iets.
MAX_PAGINAS = 10
# LinkedIn-subdomeinen die afwijken van de ISO-code.
SUBDOMEIN_LAND = {"uk": "GB"}
LOCATIE = re.compile(r"(?:Location|Locatie|Standort|Lieu|Ubicación|Localização|Località|Lokalizacja|Plats|Sted|Sijainti|Umístění)\s*[:·]\s*([^·|\n]{2,60})", re.I)


def _aanbieder() -> str | None:
    if config.WEB_ZOEK_AANBIEDER in AANBIEDERS:
        sleutel = AANBIEDERS[config.WEB_ZOEK_AANBIEDER][0]
        return config.WEB_ZOEK_AANBIEDER if getattr(config, sleutel) else None
    return next((n for n, (s, _) in AANBIEDERS.items() if getattr(config, s)), None)


@registreer
class WebBron(Bron):
    id = "linkedin"
    label = "LinkedIn (via zoekmachine)"
    kort = "LinkedIn"
    uitleg = "openbare LinkedIn-profielen via zoekresultaten; LinkedIn zelf wordt niet bezocht"
    website = "https://www.linkedin.com"
    api_hosts = {h for _, h in AANBIEDERS.values()}
    gevonden_via = "uw openbare LinkedIn-profiel"
    min_vertraging = 0.3

    @classmethod
    def status(cls):
        a = _aanbieder()
        if a:
            return True, f"via {a}"
        return False, "Vul SERPER_API_KEY, BRAVE_API_KEY of LINKUP_API_KEY in .env in."

    def zoek(self, plan: dict) -> Iterator[dict]:
        aanbieder = _aanbieder()
        if not aanbieder:
            raise Overgeslagen("geen zoekmachine-sleutel ingesteld")
        gekozen = set(self.job.landen)
        vragen = [v for v in plan.get("web") or [] if v.get("q") and (not v.get("land") or v["land"] in gekozen)]
        # Landen zonder eigen vraag: algemene vraag (zonder land) plus de landnaam.
        algemeen = next((v["q"] for v in plan.get("web") or [] if not v.get("land")), None)
        if not algemeen and plan.get("functietitels"):
            algemeen = "(" + " OR ".join(f'"{t}"' for t in plan["functietitels"][:6]) + ")"
        met_vraag = {v.get("land") for v in vragen}
        if algemeen:
            for land in self.job.landen:
                if land not in met_vraag:
                    vragen.append({"land": land, "q": f'{algemeen} "{landen.engels(land)}"'})
        if not vragen:
            raise Overgeslagen("geen zoekvragen in het zoekplan")
        # Vragen per land eerst (die zijn gerichter): landen met de werktaal van de vacature, daarna de grootste.
        volgorde = landen.op_taal(self.job.landen, plan.get("talen"))
        vragen.sort(key=lambda v: (not v.get("land"), volgorde.index(v["land"]) if v.get("land") in volgorde else 99))
        # Nog niet genoeg mensen na het zoekplan? Dan verbreden: Engelse functietitels per land,
        # daarna elke functietitel los. Andere woorden geven bij de zoekmachine andere profielen.
        extra = []
        if plan.get("functietitels_en"):
            engels = "(" + " OR ".join(f'"{t}"' for t in plan["functietitels_en"][:6]) + ")"
            extra += [{"land": c, "q": f'{engels} "{landen.engels(c)}"'} for c in volgorde]
        extra += [{"land": "", "q": f'"{t}"'} for t in plan.get("functietitels") or []]
        al = {v["q"] for v in vragen}
        vragen += [v for v in extra if v["q"] not in al]

        gezien: set[str] = set()
        for vraag in vragen:
            for pagina in range(1, MAX_PAGINAS + 1):
                self.job.check_stop()
                resultaten = self._zoek(aanbieder, f"site:linkedin.com/in {vraag['q']}", vraag.get("land"), pagina)
                nieuw = 0
                for r in resultaten:
                    k = self._kandidaat(r, vraag.get("land"))
                    if not k or k["slug"] in gezien:
                        continue
                    if k["_code"] and k["_code"] not in gekozen:
                        continue
                    if not k["_code"] and not vraag.get("land"):
                        continue  # land onbekend bij een vraag zonder land: kan iemand van buiten Europa zijn
                    gezien.add(k["slug"])
                    nieuw += 1
                    k.pop("_code")
                    yield k
                    if len(gezien) >= self.job.max_per_bron:
                        return
                self.log("info", f"[{vraag.get('land') or 'EU'}] {vraag['q'][:70]} p{pagina}: {len(resultaten)} resultaten, {nieuw} nieuwe profielen")
                if nieuw == 0 or len(resultaten) < 8 or aanbieder == "linkup":
                    break

    # ---- zoekmachines --------------------------------------------------------
    def _zoek(self, aanbieder: str, q: str, land: str | None, pagina: int) -> list[dict]:
        if aanbieder == "serper":
            body = {"q": q, "num": 10, "page": pagina}
            if land:
                body["gl"] = land.lower()
            r = self.post("https://google.serper.dev/search", json=body, headers={"X-API-KEY": config.SERPER_API_KEY})
            self._check(r, "Serper")
            return [{"titel": x.get("title", ""), "url": x.get("link", ""), "tekst": x.get("snippet", "")} for x in r.json().get("organic", [])]
        if aanbieder == "brave":
            params = {"q": q, "count": 20, "offset": pagina - 1}
            if land:
                params["country"] = "GB" if land == "GB" else land
            r = self.get("https://api.search.brave.com/res/v1/web/search", params=params,
                         headers={"X-Subscription-Token": config.BRAVE_API_KEY, "Accept": "application/json"})
            self._check(r, "Brave")
            return [{"titel": x.get("title", ""), "url": x.get("url", ""), "tekst": re.sub(r"<[^>]+>", "", x.get("description", ""))}
                    for x in (r.json().get("web") or {}).get("results", [])]
        r = self.post("https://api.linkup.so/v1/search", json={"q": q, "depth": "standard", "outputType": "searchResults",
                                                                "includeDomains": ["linkedin.com"]},
                      headers={"Authorization": f"Bearer {config.LINKUP_API_KEY}"})
        self._check(r, "Linkup")
        return [{"titel": x.get("name", ""), "url": x.get("url", ""), "tekst": x.get("content", "")[:500]} for x in r.json().get("results", [])]

    @staticmethod
    def _check(r, naam: str) -> None:
        if r.status_code in (401, 403):
            raise RuntimeError(f"{naam}: API-sleutel geweigerd (HTTP {r.status_code})")
        if r.status_code == 402:
            raise RuntimeError(f"{naam}: tegoed op")
        if r.status_code != 200:
            raise RuntimeError(f"{naam} gaf HTTP {r.status_code}: {r.text[:200]}")

    # ---- resultaat -> kandidaat ------------------------------------------------
    def _kandidaat(self, r: dict, vraag_land: str | None) -> dict | None:
        url = urlparse(r["url"])
        if not url.hostname or not url.hostname.endswith("linkedin.com") or not url.path.startswith("/in/"):
            return None
        profiel_id = url.path.split("/")[2].lower() if len(url.path.split("/")) > 2 else ""
        if not profiel_id:
            return None
        titel = re.sub(r"\s*[|·-]\s*LinkedIn\s*$", "", r["titel"]).strip()
        delen = [d.strip() for d in re.split(r"\s+[–—-]\s+", titel) if d.strip()]
        if not delen or len(delen[0]) > 60 or "linkedin" in delen[0].lower():
            return None
        naam = delen[0]
        headline = " – ".join(delen[1:]) or None
        sub = url.hostname.split(".")[0]
        code = SUBDOMEIN_LAND.get(sub, sub.upper()) if sub not in ("www", "linkedin") else None
        if code and not landen.naam(code):
            return None  # profiel uit een land buiten Europa, bijvoorbeeld in.linkedin.com
        tekst = r.get("tekst") or ""
        m = LOCATIE.search(tekst)
        stad = m.group(1).strip() if m else None
        if not code and stad:
            code = landen.code(stad.split(",")[-1].strip())
        code = code or vraag_land
        return {
            "_code": code,
            "slug": f"linkedin-{profiel_id}",
            "bron_url": f"https://www.linkedin.com/in/{profiel_id}",
            "naam": naam,
            "headline": headline or (tekst[:120] if tekst else None),
            "stad": stad,
            "land": landen.naam(code),
            "over": f"Uit zoekresultaat: {tekst}" if tekst else None,
            "ervaring": [],
            "opleiding": [],
            "vaardigheden": [],
            "talen": [],
            "open_voor_werk": 1 if re.search(r"open to work|#opentowork|looking for", tekst, re.I) else 0,
            "email": None,
        }
