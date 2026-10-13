"""Regelgebaseerde matching (werkt zonder AI).

Dit is bewust simpel en uitlegbaar: per harde eis een status plus een zin
uitleg. Met een OpenAI-sleutel neemt ai.py deze taak over; zonder sleutel
is dit de terugvaloptie. Zo kun je in het onderzoek beide vergelijken.
"""
from __future__ import annotations

import re
import time

from sourcing import landen

HUIDIG_JAAR = time.localtime().tm_year

ZOEKTERMEN = {
    "dier": ["veterinar", "dierenarts", "tierarzt", "tierärzt", "weterynar", "vétérinaire", "medic veterinar", "médica veterinária"],
    "data": ["data engineer", "data scientist", "data-analist", "datenanalyst", "analytics engineer", "bi developer", "machine learning", "data architect"],
    "man": ["teamleider", "afdelingshoofd", "manager", "teamleiter", "head of"],
    "anders": [],
}

# Synoniemen in meerdere talen. Zonder AI is dit de enige manier om een
# Nederlandse eis te koppelen aan een Engels of Duits profiel.
SYNONIEMEN = {
    "keuring": ["keuring", "keur", "inspect", "fleischuntersuchung", "ispezion", "inspekc", "controle", "kontroll", "official control", "officiële controle", "audit", "toezicht"],
    "inspectie": ["inspect", "keuring", "ispezion", "inspekc", "kontroll", "toezicht", "controle"],
    "voedselveiligheid": ["voedselveilig", "food safety", "lebensmittel", "sicurezza alimentare", "haccp", "seguridad alimentaria"],
    "dierenwelzijn": ["dierenwelzijn", "animal welfare", "tierschutz", "welfare"],
    "slachthuis": ["slacht", "slaughter", "schlacht", "carni", "meat"],
    "vlees": ["vlees", "meat", "fleisch", "carni", "carne"],
    "leidinggeven": ["leidinggev", "leiding", "teamleider", "manager", "leading", "people management", "coaching"],
    "python": ["python"],
    "sql": ["sql"],
    "azure": ["azure"],
    "cloud": ["azure", "aws", "gcp", "cloud", "databricks", "snowflake"],
}

DOMEIN_OPLEIDING = {
    "dier": ["diergeneeskunde", "veterin", "tiermedizin", "weterynar", "vétérinaire", "medic veterinar"],
    "data": ["data", "informatica", "computer", "econometrie", "wiskunde", "statist"],
    "man": ["bedrijfskunde", "bestuurskunde", "management", "master", "msc", "ma "],
    "anders": [],
}

TALEN_ALIAS = {
    "nederlands": "Nederlands", "dutch": "Nederlands",
    "engels": "Engels", "english": "Engels",
    "duits": "Duits", "german": "Duits", "deutsch": "Duits",
    "frans": "Frans", "french": "Frans",
    "spaans": "Spaans", "italiaans": "Italiaans", "pools": "Pools", "portugees": "Portugees", "roemeens": "Roemeens",
}
NIVEAU_WAARDE = {"A1": 1, "A2": 2, "B1": 3, "B2": 4, "C1": 5, "C2": 6, "Moedertaal": 7}
STOPWOORDEN = set("de het een en of met in op van voor aan bij om te is zijn heeft hebben minimaal minstens ervaring kennis niveau goede goed bereid werken the and with of to in at".split())


def jaren_ervaring(ervaring: list[dict]) -> int:
    jaren = set()
    for e in ervaring or []:
        start = e.get("start_jaar")
        eind = e.get("eind_jaar") or HUIDIG_JAAR
        if start:
            jaren.update(range(int(start), int(eind)))
    return len(jaren)


def profieltekst(k: dict) -> str:
    delen = [k.get("headline") or "", k.get("over") or ""]
    for e in k.get("ervaring") or []:
        delen += [e.get("titel") or "", e.get("bedrijf") or "", e.get("omschrijving") or ""]
    delen += [(v.get("naam") or "") if isinstance(v, dict) else str(v) for v in (k.get("vaardigheden") or [])]
    return " ".join(delen).lower()


def _taalniveau(k: dict, taal: str) -> str | None:
    for t in k.get("talen") or []:
        if t.get("taal") == taal:
            return t.get("niveau")
    return None


def _taal_eis(eis: str, k: dict) -> dict | None:
    laag = eis.lower()
    genoemd = [v for a, v in TALEN_ALIAS.items() if re.search(rf"\b{a}\b", laag)]
    genoemd = list(dict.fromkeys(genoemd))
    if not genoemd:
        return None
    m = re.search(r"\b([abc][12])\b", laag)
    vereist = m.group(1).upper() if m else "B2"
    beste, beste_taal = 0, None
    delen = []
    for taal in genoemd:
        niveau = _taalniveau(k, taal)
        if niveau:
            delen.append(f"{taal} {niveau.lower() if niveau == 'Moedertaal' else niveau}")
            if NIVEAU_WAARDE.get(niveau, 0) > beste:
                beste, beste_taal = NIVEAU_WAARDE[niveau], taal
        else:
            delen.append(f"geen {taal}")
    uitleg = ", ".join(delen)
    uitleg = uitleg[:1].upper() + uitleg[1:] + "."
    if not k.get("talen"):
        return {"eis": eis, "status": "Onbekend", "uitleg": "Geen talen gevonden in het profiel."}
    if beste >= NIVEAU_WAARDE[vereist]:
        return {"eis": eis, "status": "Voldaan", "uitleg": uitleg}
    if beste >= NIVEAU_WAARDE[vereist] - 1 and beste_taal:
        return {"eis": eis, "status": "Deels", "uitleg": uitleg}
    return {"eis": eis, "status": "Niet voldaan", "uitleg": uitleg}


def _diploma_eis(eis: str, k: dict, vak: str) -> dict | None:
    laag = eis.lower()
    if not re.search(r"diploma|opleiding|master|bachelor|graad|degree|erkend|studie|afgestudeerd", laag):
        return None
    termen = list(DOMEIN_OPLEIDING.get(vak, []))
    termen += [w for w in re.findall(r"[a-zà-ÿ]{5,}", laag) if w not in STOPWOORDEN and w not in ("diploma", "erkend", "opleiding")]
    for o in k.get("opleiding") or []:
        tekst = f"{o.get('graad', '')} {o.get('instelling', '')}".lower()
        if any(t in tekst for t in termen):
            return {"eis": eis, "status": "Voldaan", "uitleg": f"{o.get('graad')}, {o.get('instelling')} ({o.get('eind_jaar')})"}
    if k.get("opleiding"):
        o = k["opleiding"][0]
        return {"eis": eis, "status": "Deels", "uitleg": f"Opleiding gevonden ({o.get('graad')}), maar niet duidelijk passend."}
    return {"eis": eis, "status": "Onbekend", "uitleg": "Geen opleiding gevonden in het profiel."}


def _jaren_eis(eis: str, k: dict) -> dict | None:
    m = re.search(r"(\d+)\s*\+?\s*(jaar|jr|years)", eis.lower())
    if not m:
        return None
    nodig = int(m.group(1))
    heeft = jaren_ervaring(k.get("ervaring"))
    status = "Voldaan" if heeft >= nodig else ("Deels" if heeft >= nodig * 0.6 else "Niet voldaan")
    return {"eis": eis, "status": status, "uitleg": f"{heeft} jaar werkervaring gevonden."}


def _verhuis_eis(eis: str, k: dict) -> dict | None:
    laag = eis.lower()
    if not re.search(r"bereid|verhuiz|relocat|in nederland|naar nederland|werken in", laag):
        return None
    if k.get("land") == "Nederland":
        return {"eis": eis, "status": "Voldaan", "uitleg": f"Woont al in Nederland ({k.get('stad')})."}
    over = (k.get("over") or "").lower()
    if re.search(r"nederland|netherlands|niederlande", over):
        return {"eis": eis, "status": "Voldaan", "uitleg": "Noemt in het profiel dat hij/zij open staat voor werk in Nederland."}
    if re.search(r"relocat|abroad|buitenland|within the eu", over):
        return {"eis": eis, "status": "Deels", "uitleg": "Staat open voor werk in het buitenland, Nederland niet genoemd."}
    if k.get("open_voor_werk"):
        return {"eis": eis, "status": "Deels", "uitleg": "Staat open voor werk, maar noemt geen verhuizing."}
    return {"eis": eis, "status": "Onbekend", "uitleg": "Hierover staat niets in de bronnen."}


def _algemene_eis(eis: str, k: dict) -> dict:
    woorden = [w for w in re.findall(r"[a-zà-ÿ0-9]{4,}", eis.lower()) if w not in STOPWOORDEN]
    if not woorden:
        return {"eis": eis, "status": "Onbekend", "uitleg": "Eis te algemeen om automatisch te controleren."}
    tekst = profieltekst(k)
    treffers = 0
    for w in woorden:
        stam = w[:-2] if w.endswith("en") and len(w) > 6 else w
        groep = [stam]
        for sleutel, syn in SYNONIEMEN.items():
            if stam.startswith(sleutel[:5]) or sleutel.startswith(stam[:5]):
                groep += syn
        if any(s in tekst for s in groep):
            treffers += 1
    ratio = treffers / len(woorden)
    # Zoek bewijs in de ervaring
    bewijs = None
    for e in k.get("ervaring") or []:
        etekst = f"{e.get('titel', '')} {e.get('omschrijving', '')}".lower()
        for w in woorden:
            stam = w[:-2] if w.endswith("en") and len(w) > 6 else w
            groep = [stam] + [s for key, syn in SYNONIEMEN.items() if stam.startswith(key[:5]) for s in syn]
            if any(s in etekst for s in groep):
                duur = (e.get("eind_jaar") or HUIDIG_JAAR) - (e.get("start_jaar") or HUIDIG_JAAR)
                bewijs = f"{duur} jaar als {e.get('titel')} bij {e.get('bedrijf')}"
                break
        if bewijs:
            break
    if ratio >= 0.6:
        return {"eis": eis, "status": "Voldaan", "uitleg": (bewijs or "Komt terug in het profiel") + "."}
    if ratio > 0:
        return {"eis": eis, "status": "Deels", "uitleg": (bewijs or "Gedeeltelijk terug te vinden in het profiel") + "."}
    return {"eis": eis, "status": "Onbekend", "uitleg": "Niets over gevonden in het profiel."}


def beoordeel_eis(eis: str, k: dict, vak: str) -> dict:
    for fn in (lambda: _taal_eis(eis, k), lambda: _jaren_eis(eis, k), lambda: _verhuis_eis(eis, k), lambda: _diploma_eis(eis, k, vak)):
        r = fn()
        if r:
            return r
    return _algemene_eis(eis, k)


STATUS_PUNTEN = {"Voldaan": 1.0, "Deels": 0.5, "Onbekend": 0.2, "Niet voldaan": 0.0}


def beoordeel(k: dict, z: dict) -> dict:
    """Geeft score (0-100), eis_resultaten, reden en samenvatting."""
    vak = z.get("vakgebied") or "anders"
    if k.get("prive"):
        return {
            "score": 15,
            "eis_resultaten": [{"eis": e, "status": "Onbekend", "uitleg": "Privéprofiel: geen gegevens zichtbaar."} for e in z.get("eisen") or []],
            "reden": "Privéprofiel, te weinig informatie",
            "samenvatting": f"Privéprofiel. Alleen de kop is zichtbaar: {k.get('headline')}.",
            "beoordeeld_door": "regels",
        }

    eisen = [{**beoordeel_eis(e, k, vak), "soort": "eis"} for e in (z.get("eisen") or [])]
    wensen = [{**beoordeel_eis(e, k, vak), "soort": "wens"} for e in (z.get("wensen") or [])]
    resultaten = eisen + wensen
    eis_score = sum(STATUS_PUNTEN[r["status"]] for r in eisen) / len(eisen) if eisen else 0.5

    plan_titels = [t.lower() for t in (z.get("zoekplan") or {}).get("functietitels") or []]
    termen = plan_titels or ZOEKTERMEN.get(vak) or [w.lower() for w in (z.get("titel") or "").split()]
    headline = (k.get("headline") or "").lower()
    huidige = (k.get("ervaring") or [{}])[0]
    huidig_tekst = f"{headline} {(huidige.get('titel') or '').lower()} {(huidige.get('omschrijving') or '').lower()}"
    # a) past het beroep?  b) past de specialisatie uit de functietitel (bijv. 'keuringen')?
    if any(t in headline for t in termen):
        beroep = 1.0
    elif any(t in (e.get("titel") or "").lower() for e in k.get("ervaring") or [] for t in termen):
        beroep = 0.6
    else:
        beroep = 0.1
    spec_woorden = [w for w in re.findall(r"[a-zà-ÿ]{4,}", (z.get("titel") or "").lower())
                    if w not in STOPWOORDEN and not any(w.startswith(t[:5]) for t in termen)]
    if spec_woorden:
        groepen = []
        for w in spec_woorden:
            stam = w[:-2] if w.endswith("en") and len(w) > 6 else w
            groepen.append([stam] + [s for key, syn in SYNONIEMEN.items() if stam.startswith(key[:5]) or key.startswith(stam[:5]) for s in syn])
        spec = sum(any(s in huidig_tekst for s in g) for g in groepen) / len(groepen)
    else:
        spec = beroep
    relevantie = 0.5 * beroep + 0.5 * spec

    gevraagd = z.get("talen") or []
    taal_score = 0.5
    if gevraagd:
        beste = max((NIVEAU_WAARDE.get(_taalniveau(k, t) or "", 0) for t in gevraagd), default=0)
        taal_score = {7: 1.0, 6: 1.0, 5: 0.9, 4: 0.75, 3: 0.4, 2: 0.15}.get(beste, 0.0)

    jaren = jaren_ervaring(k.get("ervaring"))
    niveau = z.get("ervaring") or "ervaren"
    minimum = {"start": 0, "ervaren": 5, "senior": 10}.get(niveau, 0)
    if niveau == "start":
        erv_score = 1.0 if jaren <= 4 else 0.7
    elif jaren < minimum - 2:
        erv_score = 0.2
    elif jaren < minimum:
        erv_score = 0.5
    else:
        erv_score = 0.7 + 0.3 * min(jaren - minimum, 10) / 10

    gekozen = [landen.naam(c) or c for c in z.get("landen") or []]
    land_score = 1.0 if (not gekozen or k.get("land") in gekozen) else 0.4
    beschikbaar = 1.0 if (k.get("open_voor_werk") or k.get("land") == "Nederland") else 0.3

    score = round(100 * (0.45 * eis_score + 0.25 * relevantie + 0.1 * taal_score + 0.1 * erv_score
                         + 0.05 * land_score + 0.05 * beschikbaar))

    talen_txt = ", ".join(
        f"{t['taal']} {t['niveau']}" for t in (k.get("talen") or []) if t.get("niveau") != "Moedertaal"
    )
    reden_delen = []
    if huidige.get("titel"):
        reden_delen.append(f"{jaren} jaar ervaring, nu {huidige.get('titel')}")
    if talen_txt:
        reden_delen.append(talen_txt)
    voldaan = sum(r["status"] == "Voldaan" for r in eisen)
    if eisen:
        reden_delen.append(f"{voldaan}/{len(eisen)} eisen voldaan")

    samenvatting = (
        f"{k.get('headline') or 'Profiel'} in {', '.join(x for x in (k.get('stad'), k.get('land')) if x) or 'onbekende plaats'}. "
        f"{jaren} jaar werkervaring"
        + (f"; nu {huidige.get('titel')} bij {huidige.get('bedrijf')}" if huidige.get("titel") else "")
        + "."
        + (f" Spreekt {', '.join(t['taal'] + ' (' + t['niveau'].lower() + ')' if t['niveau'] == 'Moedertaal' else t['taal'] + ' ' + t['niveau'] for t in k.get('talen') or [])}." if k.get("talen") else "")
    )
    return {
        "score": max(0, min(100, score)),
        "eis_resultaten": resultaten,
        "reden": " · ".join(reden_delen),
        "samenvatting": samenvatting,
        "beoordeeld_door": "regels",
    }


def zoektermen(z: dict) -> list[str]:
    vak = z.get("vakgebied") or "anders"
    termen = list(ZOEKTERMEN.get(vak, []))
    titel = (z.get("titel") or "").strip().lower()
    if titel and not any(t in titel for t in termen):
        termen.append(titel)
    if not termen and titel:
        termen = [titel]
    return termen


def eisen_uit_tekst(tekst: str) -> list[str]:
    """Simpele heuristiek: opsommingstekens en zinnen met eis-woorden."""
    kandidaten = []
    for regel in re.split(r"[\n\r]+|(?<=[.!?])\s+", tekst or ""):
        r = regel.strip(" -•*\t")
        if 8 <= len(r) <= 140 and re.search(r"vereist|ervaring|diploma|niveau|kennis|beheers|spreek|bereid|jaar|opleiding|rijbewijs|registratie|je hebt|je bent|je spreekt", r.lower()):
            kandidaten.append(r.rstrip("."))
    return list(dict.fromkeys(kandidaten))[:8]
