"""Bron: onderzoekers via OpenAlex (publicaties) en ORCID. Echte data, open API's.

Stappen
1. OpenAlex: recente publicaties zoeken op de onderzoeksonderwerpen uit het
   zoekplan, met auteurs aan een instelling in een van de gekozen landen
   (alle landen in één filter).
2. OpenAlex: de auteursprofielen per 50 ophalen.
3. ORCID: heeft een auteur een ORCID-iD? Dan ook functietitels, werkgevers en
   opleidingen uit het openbare record.

Dataminimalisatie: geen e-mailadressen, 'open_voor_werk' blijft 0.
"""
from __future__ import annotations

import time
from typing import Iterator

import config
from sourcing import landen
from sourcing.bronnen.basis import Bron, Overgeslagen, registreer
from sourcing.bronnen.orcid import haal_profiel

OPENALEX = "https://api.openalex.org"
RECENTE_JAREN = 6


@registreer
class OpenAlexBron(Bron):
    id = "openalex"
    label = "OpenAlex (publicaties, met ORCID)"
    kort = "OpenAlex"
    uitleg = "auteurs van recente vakpublicaties, aangevuld met hun ORCID-profiel"
    website = "https://openalex.org"
    api_hosts = {"api.openalex.org", "pub.orcid.org"}
    standaard_aan = False  # aanzetten voor onderzoeksfuncties
    gevonden_via = "uw publicaties in de openbare database OpenAlex"

    def zoek(self, plan: dict) -> Iterator[dict]:
        onderwerpen = plan.get("onderzoeksonderwerpen") or []
        if not onderwerpen:
            raise Overgeslagen("de vacature heeft geen onderwerpen waarover kandidaten publiceren")
        job = self.job
        codes = job.landen
        vanaf = time.gmtime().tm_year - RECENTE_JAREN
        maximum = job.max_per_bron

        # auteur-id -> (landcode, voorbeeldpublicatie)
        auteurs: dict[str, tuple[str, dict]] = {}
        for onderwerp in onderwerpen:
            cursor = "*"
            paginas = 0
            while cursor and len(auteurs) < maximum and paginas < 25:
                job.check_stop()
                data = self._openalex("/works", {
                    "filter": f"title_and_abstract.search:{onderwerp},authorships.institutions.country_code:{'|'.join(codes)},"
                              f"from_publication_date:{vanaf}-01-01",
                    "select": "id,display_name,publication_year,authorships",
                    "sort": "publication_date:desc", "per_page": 100, "cursor": cursor,
                })
                paginas += 1
                werken = data.get("results", [])
                nieuw = 0
                for werk in werken:
                    per_werk = 0  # max 2 auteurs per publicatie, voor spreiding
                    for a in werk.get("authorships", []):
                        if per_werk >= 2:
                            break
                        aid = ((a.get("author") or {}).get("id") or "").rsplit("/", 1)[-1]
                        land = next((i.get("country_code") for i in a.get("institutions") or [] if i.get("country_code") in codes), None)
                        if aid and land and aid not in auteurs and len(auteurs) < maximum:
                            auteurs[aid] = (land, werk)
                            nieuw += 1
                            per_werk += 1
                self.log("info", f"'{onderwerp}' pagina {paginas}: {len(werken)} publicaties, {nieuw} nieuwe auteurs "
                                 f"(totaal {data.get('meta', {}).get('count')} publicaties)")
                cursor = data.get("meta", {}).get("next_cursor") if len(werken) == 100 else None
            if len(auteurs) >= maximum:
                break
        self.log("ok", f"{len(auteurs)} unieke auteurs gevonden, profielen ophalen")

        ids = list(auteurs)
        for i in range(0, len(ids), 50):
            blok = ids[i:i + 50]
            data = self._openalex("/authors", {
                "filter": "id:" + "|".join(blok),
                "select": "id,display_name,orcid,last_known_institutions,affiliations,topics,works_count,cited_by_count",
                "per_page": 50,
            })
            for auteur in data.get("results", []):
                job.check_stop()
                aid = auteur["id"].rsplit("/", 1)[-1]
                land, werk = auteurs.get(aid, (None, {}))
                yield self._naar_kandidaat(auteur, self._orcid(auteur.get("orcid")), land, werk)

    def _openalex(self, pad: str, params: dict) -> dict:
        if config.OPENALEX_API_KEY:
            params["api_key"] = config.OPENALEX_API_KEY
        if config.OPENALEX_MAILTO:
            params["mailto"] = config.OPENALEX_MAILTO
        r = self.get(f"{OPENALEX}{pad}", params=params, headers={"accept": "application/json"})
        if r.status_code != 200:
            raise RuntimeError(f"OpenAlex gaf HTTP {r.status_code}: {r.text[:200]}")
        return r.json()

    def _orcid(self, orcid_url: str | None) -> dict | None:
        if not orcid_url:
            return None
        orcid_id = orcid_url.rstrip("/").rsplit("/", 1)[-1]
        return haal_profiel(self, orcid_id)

    def _naar_kandidaat(self, a: dict, orcid: dict | None, land: str | None, werk: dict) -> dict:
        huidig_jaar = time.gmtime().tm_year
        instelling = (a.get("last_known_institutions") or [{}])[0]
        topics = a.get("topics") or []
        ervaring = list((orcid or {}).get("ervaring") or [])
        if not ervaring:
            # Geen ORCID (of leeg): werkplekken afleiden uit de OpenAlex-affiliaties.
            for af in sorted(a.get("affiliations") or [], key=lambda x: -max(x.get("years") or [0])):
                jaren = af.get("years") or []
                if jaren:
                    ervaring.append({
                        "titel": "Onderzoeker / auteur",
                        "bedrijf": (af.get("institution") or {}).get("display_name"),
                        "start_jaar": min(jaren),
                        "eind_jaar": None if max(jaren) >= huidig_jaar - 1 else max(jaren),
                        "omschrijving": None,
                    })
        huidige = next((e for e in ervaring if e["eind_jaar"] is None), None)
        if huidige and huidige["titel"] != "Onderzoeker / auteur":
            headline = f"{huidige['titel']} bij {huidige['bedrijf']}"
        else:
            headline = f"Onderzoeker bij {instelling.get('display_name') or 'onbekende instelling'}"
        if topics:
            headline += f" · {topics[0]['display_name']}"
        over = (orcid or {}).get("bio") or (
            f"Publiceert over {', '.join(t['display_name'] for t in topics[:3]) or 'onbekende onderwerpen'}. "
            f"{a.get('works_count', 0)} publicaties, {a.get('cited_by_count', 0)} keer geciteerd.")
        if werk.get("display_name"):
            over += f" Gevonden via: \"{werk['display_name']}\" ({werk.get('publication_year')})."
        trefwoorden = (orcid or {}).get("trefwoorden") or []
        aid = a["id"].rsplit("/", 1)[-1]
        return {
            "slug": f"openalex-{aid.lower()}",
            "bron_url": a.get("orcid") or f"https://openalex.org/{aid}",
            "naam": (orcid or {}).get("naam") or a.get("display_name"),
            "headline": headline,
            "stad": (orcid or {}).get("stad"),
            "land": landen.naam(instelling.get("country_code")) or landen.naam(land),
            "over": over,
            "ervaring": ervaring[:10],
            "opleiding": ((orcid or {}).get("opleiding") or [])[:5],
            "vaardigheden": [{"naam": t["display_name"], "aanbevelingen": t.get("count", 0)} for t in topics[:8]]
                            + [{"naam": k, "aanbevelingen": 0} for k in trefwoorden[:8]],
            "talen": [],
            "open_voor_werk": 0,
            "email": None,
        }
