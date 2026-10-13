"""Koppeling met een taalmodel.

Aanbieders (zie config.AANBIEDERS): mistral, ollama, openrouter, openai.
Allemaal spreken ze het OpenAI-compatibele chat-protocol.

Twee modellen per aanbieder:
- model_slim: één keer per zoekopdracht, voor het zoekplan uit de vacaturetekst.
- model:      per kandidaat (beoordelen en mail). Snel en goedkoop.

Zonder beschikbare aanbieder valt alles terug op regels (scoring.py, zoekplan.regels)
en sjablonen (mail.py). Dataminimalisatie: geen e-mailadres en geen achternaam
naar het model, alleen de voornaam en beroepsinformatie.
"""
from __future__ import annotations

import json
import logging
import random
import re
import threading
import time

import httpx

import config
from sourcing import bronnen, landen, zoekplan as zp

log = logging.getLogger("sourcing.ai")
_client = None
_keuze: dict | None = None
_keuze_lock = threading.Lock()


def _ollama_draait() -> bool:
    try:
        basis = config.AANBIEDERS["ollama"]["base_url"].removesuffix("/v1")
        return httpx.get(f"{basis}/api/tags", timeout=1).status_code == 200
    except httpx.HTTPError:
        return False


def kies_aanbieder(opnieuw: bool = False) -> dict:
    """Bepaalt welke aanbieder gebruikt wordt, en waarom (niet)."""
    global _keuze, _client
    with _keuze_lock:
        if _keuze is not None and not opnieuw:
            return _keuze
        _client = None
        gewenst = config.LLM_PROVIDER
        keuze = {"naam": None, "label": "Geen AI (regels en sjablonen)", "model": None, "model_slim": None, "eu": True, "melding": None}

        def gebruik(naam: str) -> dict:
            a = config.AANBIEDERS[naam]
            return {"naam": naam, "label": a["label"], "model": a["model"], "model_slim": a["model_slim"], "eu": a["eu"], "melding": None}

        if gewenst in ("geen", "none", "uit"):
            keuze["melding"] = "AI staat uit (LLM_PROVIDER=geen)."
        elif gewenst in config.AANBIEDERS:
            a = config.AANBIEDERS[gewenst]
            if not a["eu"] and config.ALLEEN_EU:
                keuze["melding"] = f"{a['label']} is geblokkeerd omdat ALLEEN_EU=true."
            elif gewenst == "ollama" and not _ollama_draait():
                keuze["melding"] = "Ollama is gekozen maar draait niet op deze computer."
            elif gewenst != "ollama" and not a["sleutel"]:
                keuze["melding"] = f"Geen API-sleutel voor {a['label']}."
            else:
                keuze = gebruik(gewenst)
        else:  # auto
            kandidaten = [n for n in ("mistral", "openrouter", "openai") if config.AANBIEDERS[n]["sleutel"]]
            toegestaan = [n for n in kandidaten if config.AANBIEDERS[n]["eu"] or not config.ALLEEN_EU]
            if toegestaan:
                keuze = gebruik(toegestaan[0])
            elif _ollama_draait():
                keuze = gebruik("ollama")
            elif kandidaten:
                keuze["melding"] = "Er is wel een sleutel, maar die aanbieder valt buiten de EU en ALLEEN_EU=true."
            else:
                keuze["melding"] = "Geen taalmodel gevonden. Zet een API-sleutel in .env of start Ollama."
        _keuze = keuze
        return keuze


def beschikbaar() -> bool:
    return kies_aanbieder()["naam"] is not None


def model(slim: bool = False) -> str | None:
    k = kies_aanbieder()
    return k["model_slim"] if slim else k["model"]


def _get_client():
    global _client
    if _client is None:
        from openai import OpenAI
        naam = kies_aanbieder()["naam"]
        a = config.AANBIEDERS[naam]
        kw = {"api_key": a["sleutel"], "timeout": 300 if naam == "ollama" else 180, "max_retries": 2}
        if a["base_url"]:
            kw["base_url"] = a["base_url"]
        if naam == "openrouter":
            kw["default_headers"] = {"X-Title": "Slimme Sourcing"}
        _client = OpenAI(**kw)
    return _client


def _redeneermodel(m: str) -> bool:
    return bool(re.match(r"^(gpt-5|o\d)", m or ""))


def _json_chat(systeem: str, gebruiker: str, slim: bool = False, temperatuur: float = 0.2) -> dict:
    m = model(slim)
    extra: dict = {}
    if _redeneermodel(m):
        # Redeneermodellen: geen temperatuur; wel aangeven hoe diep ze moeten nadenken.
        extra["reasoning_effort"] = config.AI_DENKWERK_SLIM if slim else config.AI_DENKWERK
    else:
        extra["temperature"] = temperatuur
    if kies_aanbieder()["naam"] == "openrouter":
        a = config.AANBIEDERS["openrouter"]
        provider = {"require_parameters": True}
        if a["aanbieders"]:
            provider |= {"only": a["aanbieders"], "allow_fallbacks": False}
        if a["privacy"]:
            provider |= {"zdr": True, "data_collection": "deny"}
        extra["extra_body"] = {"provider": provider}
    from openai import RateLimitError
    for poging in range(12):
        try:
            resp = _get_client().chat.completions.create(
                model=m,
                response_format={"type": "json_object"},
                messages=[{"role": "system", "content": systeem}, {"role": "user", "content": gebruiker}],
                **extra,
            )
            break
        except RateLimitError as e:
            # Limiet per minuut: even wachten en opnieuw. Quotum/tegoed op: meteen stoppen.
            if "quota" in str(e).lower() or poging == 11:
                raise
            m_wacht = re.search(r"try again in ([\d.]+)(ms|s)", str(e))
            wacht = (float(m_wacht.group(1)) / (1000 if m_wacht.group(2) == "ms" else 1)) if m_wacht else 2 ** min(poging, 5)
            time.sleep(min(60.0, wacht + random.uniform(0.5, 2.0) * (poging + 1)))
    tekst = resp.choices[0].message.content or "{}"
    tekst = tekst.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(tekst)


# ---------------------------------------------------------------------------
# Zoekplan
# ---------------------------------------------------------------------------
ZOEKPLAN_PROMPT = f"""Je bent een ervaren Europese sourcing-specialist (recruiter) voor {config.ORGANISATIE}
({config.ORGANISATIE_VOLUIT}). Je krijgt een volledige vacaturetekst. Maak een zoekplan om in HEEL EUROPA
passende kandidaten te vinden, ook mensen die niet actief zoeken.

Denk na over:
- Hoe heet deze functie in de verschillende Europese landen en talen? Gebruik de echte, lokale functietitels
  en ambtelijke titels (bijv. NL 'toezichthoudend dierenarts', DE 'Amtstierarzt', PL 'lekarz weterynarii',
  FR 'vétérinaire inspecteur', ES 'veterinario oficial', IT 'veterinario ufficiale', RO 'medic veterinar oficial').
  Ook synoniemen en aanverwante functies waar goede kandidaten vandaan komen.
- Wat zijn de echte harde eisen (diploma, registratie, jaren ervaring, taal) en wat zijn wensen?
- In welke landen is de kans op geschikte kandidaten het grootst? Beperk landen ALLEEN als de vacature dat expliciet doet;
  anders laat je 'landen' leeg (= heel Europa).

Antwoord als JSON met precies deze sleutels:
- titel: korte, duidelijke functietitel in het Nederlands
- samenvatting: 2 zinnen in het Nederlands: wat voor iemand zoeken we
- ervaring: "start", "ervaren" of "senior"
- functietitels: 10-30 functietitels in alle relevante Europese talen (kort, zoals mensen ze in hun profiel zetten)
- functietitels_en: 3-8 Engelse functietitels
- trefwoorden: 5-15 vaardigheden/vakgebieden, kort, Engels of meertalig
- eisen: harde eisen, kort en toetsbaar, Nederlands, max 8, elk max 100 tekens
- wensen: pluspunten, Nederlands, max 6
- talen: vereiste werktalen als Nederlandse taalnamen (bijv. ["Engels"])
- landen: ISO-codes als de vacature landen beperkt, anders []
- onderzoeksonderwerpen: 3-6 specifieke Engelse onderwerpen waarover (een deel van de) geschikte kandidaten
  wetenschappelijk publiceert, bijv. bij universiteiten, instituten of overheden (voor OpenAlex).
  Alleen [] als publicaties voor dit beroep echt irrelevant zijn (bijv. chauffeur, kassamedewerker)
- github: 0-4 GitHub-zoekvragen voor gebruikers (bijv. '"data engineer" in:bio language:python', zonder location);
  [] als het geen software/data-functie is
- web: 6-20 zoekvragen voor openbare LinkedIn-profielen (zonder 'site:'), als objecten {{"land": ISO-code of "", "q": "..."}}.
  Maak per belangrijk land een vraag met de lokale functietitels, als boolean-query met OR en aanhalingstekens,
  bijv. {{"land": "PL", "q": "(\\"lekarz weterynarii\\" OR \\"inspektor weterynaryjny\\") (rzeźnia OR \\"inspekcja mięsa\\")"}}.
  Plus 1-2 algemene Engelstalige vragen met land "". Houd elke vraag korter dan 200 tekens en niet te streng."""


def zoekplan(tekst: str, titel: str = "") -> dict:
    data = _json_chat(ZOEKPLAN_PROMPT, (f"Opgegeven titel: {titel}\n\n" if titel else "") + f"VACATURETEKST:\n{tekst[:20000]}", slim=True)
    plan = zp.normaliseer(data)
    if not plan["titel"]:
        plan["titel"] = titel or "Vacature"
    return plan


# ---------------------------------------------------------------------------
# Kandidaten
# ---------------------------------------------------------------------------
def _geminimaliseerd(k: dict, kort: bool = False) -> dict:
    if kort:
        # Alleen wat nodig is om te scoren; lege velden weglaten scheelt tokens.
        d = {
            "kop": k.get("headline"),
            "plaats": ", ".join(x for x in (k.get("stad"), k.get("land")) if x) or None,
            "over": (k.get("over") or "")[:800] or None,
            "werk": [f"{e.get('titel')} @ {e.get('bedrijf')} ({e.get('start_jaar') or '?'}-{e.get('eind_jaar') or 'nu'})" for e in (k.get("ervaring") or [])[:6]],
            "opleiding": [f"{o.get('graad')} @ {o.get('instelling')} ({o.get('eind_jaar') or '?'})" for o in (k.get("opleiding") or [])[:4]],
            "vaardigheden": [v.get("naam") if isinstance(v, dict) else v for v in (k.get("vaardigheden") or [])][:12],
            "talen": [f"{t.get('taal')} {t.get('niveau')}" for t in k.get("talen") or []],
            "open_voor_werk": bool(k.get("open_voor_werk")) or None,
        }
        return {a: b for a, b in d.items() if b}
    return {
        "voornaam": (k.get("naam") or "").split(" ")[0] if not k.get("prive") else None,
        "headline": k.get("headline"),
        "woonplaats": ", ".join(x for x in (k.get("stad"), k.get("land")) if x) or "onbekend",
        "over": (k.get("over") or "")[:2000] or None,
        "ervaring": k.get("ervaring"),
        "opleiding": k.get("opleiding"),
        "vaardigheden": [v.get("naam") if isinstance(v, dict) else v for v in (k.get("vaardigheden") or [])],
        "talen": k.get("talen"),
        "open_voor_werk": bool(k.get("open_voor_werk")),
        "gevonden_via": bronnen.gevonden_via(k.get("bron_type")),
        "bron": k.get("bron_type"),
    }


def _vacature(z: dict, kort: bool = False) -> dict:
    plan = z.get("zoekplan") or {}
    if kort:
        return {"titel": z.get("titel"), "samenvatting": plan.get("samenvatting"), "ervaring": z.get("ervaring"),
                "eisen": z.get("eisen"), "wensen": z.get("wensen") or [], "werktalen": z.get("talen")}
    return {
        "titel": z.get("titel"),
        "samenvatting": plan.get("samenvatting"),
        "ervaring": z.get("ervaring"),
        "landen": [landen.naam(c) for c in z.get("landen") or []] or "heel Europa",
        "werktalen": z.get("talen"),
        "eisen": z.get("eisen"),
        "wensen": z.get("wensen") or [],
        "functietitels": plan.get("functietitels", [])[:15],
        "vacaturetekst": (z.get("tekst") or "")[:6000],
    }


TAAL = {"nl": "Nederlands", "en": "Engels", "de": "Duits", "fr": "Frans"}


BEOORDEEL_PROMPT = (
    "Beoordeel of deze kandidaat past bij de vacature. Gebruik ALLEEN het profiel; verzin niets. "
    "Profielen zijn vaak onvolledig: ontbreekt iets, dan status 'Onbekend' (niet 'Niet voldaan', dat alleen bij tegenbewijs).\n"
    "score 0-100: 85+ werkt aantoonbaar in (bijna) dezelfde functie EN het profiel toont de meeste eisen aan; 65-84 zelfde of sterk "
    "aanverwant beroep, eisen deels onbekend; 40-64 aanverwant, overstap denkbaar; 15-39 weinig relevant; <15 ander beroep of geen persoon.\n"
    "Let op:\n"
    "- Een functie aan een universiteit (promovendus, postdoc, docent, onderzoeker) is alleen 'dezelfde functie' als de vacature "
    "zelf onderzoek of onderwijs is; anders hooguit aanverwant.\n"
    "- Laat de werktaal buiten de score; die wordt apart gewogen. Geef bij 'werktaal' aan of de kandidaat de werktaal van de "
    "vacature (behalve Engels) spreekt: 'ja' als land, opleiding, werkgever of taal van het profiel dat aantoont of sterk "
    "aannemelijk maakt, 'nee' bij tegenbewijs, anders 'onbekend'.\n"
    "- Gebruik de hele schaal, ook binnen een band (bijv. 66, 71, 79), geen vaste standaardgetallen: wie meer eisen aantoont, "
    "scoort hoger.\n"
    "Per eis en per wens: status (Voldaan/Deels/Onbekend/Niet voldaan) en uitleg (max 12 woorden, Nederlands, concreet bewijs).\n"
    "JSON: {\"score\": int, \"werktaal\": \"ja\"|\"nee\"|\"onbekend\", \"r\": [[status, uitleg], ...] (eerst eisen, dan wensen, "
    "zelfde volgorde), \"reden\": max 12 woorden, \"samenvatting\": max 2 korte zinnen}"
)
# Punten eraf als niets in het profiel wijst op de vereiste werktaal. In code, zodat beide modellen het even zwaar wegen.
TAAL_STRAF = 15


def _werktaal(k: dict, z: dict, oordeel: str) -> dict | None:
    """Toets aan de werktaal van de vacature (Engels telt niet: dat spreken professionals overal)."""
    vereist = [t for t in z.get("talen") or [] if t.strip().lower() not in ("engels", "english")]
    if not vereist:
        return None
    taallanden = {c for t in vereist for c in landen.TAAL_LANDEN.get(t.strip().capitalize(), [])}
    eis = f"Werktaal: {', '.join(vereist)}"
    if landen.code(k.get("land")) in taallanden:
        return {"eis": eis, "soort": "eis", "status": "Voldaan", "uitleg": f"Woont of werkt in {k['land']}."}
    if oordeel == "ja":
        return {"eis": eis, "soort": "eis", "status": "Voldaan", "uitleg": "Profiel wijst op deze taal."}
    status = "Niet voldaan" if oordeel == "nee" else "Onbekend"
    return {"eis": eis, "soort": "eis", "status": status, "uitleg": f"Geen aanwijzing in het profiel; score -{TAAL_STRAF}."}


def beoordeel(k: dict, z: dict, taal: str, toon: str, slim: bool = False) -> dict:
    """Score + uitleg per eis. Zuinig: korte invoer, korte uitvoer, geen mail (die komt pas op verzoek).
    slim=True: tweede ronde voor de topkandidaten, met het slimme model en de hele vacaturetekst."""
    data = _json_chat(
        BEOORDEEL_PROMPT,
        json.dumps({"vacature": _vacature(z, kort=not slim), "kandidaat": _geminimaliseerd(k, kort=True)}, ensure_ascii=False),
        slim=slim,
    )
    lijst = [("eis", e) for e in z.get("eisen") or []] + [("wens", w) for w in z.get("wensen") or []]
    antwoorden = data.get("r") or []
    resultaten = []
    for i, (soort, tekst) in enumerate(lijst):
        r = antwoorden[i] if i < len(antwoorden) and isinstance(antwoorden[i], list) else ["Onbekend", ""]
        status = r[0] if r and r[0] in ("Voldaan", "Deels", "Onbekend", "Niet voldaan") else "Onbekend"
        resultaten.append({"eis": tekst, "soort": soort, "status": status, "uitleg": str(r[1]) if len(r) > 1 else ""})
    score = int(max(0, min(100, int(data.get("score", 0) or 0))))
    werktaal = _werktaal(k, z, str(data.get("werktaal") or "onbekend").strip().lower())
    if werktaal:
        resultaten.insert(len(z.get("eisen") or []), werktaal)  # na de eisen, voor de wensen
        if werktaal["status"] != "Voldaan":
            score = max(0, score - TAAL_STRAF)
    return {
        "score": score,
        "eis_resultaten": resultaten,
        "reden": data.get("reden", ""),
        "samenvatting": data.get("samenvatting", ""),
        "beoordeeld_door": "ai",
    }


# ---------------------------------------------------------------------------
# Zoeken in de resultaten
# ---------------------------------------------------------------------------
VRAAG_BLOK = 100  # profielen per AI-verzoek; meer kandidaten gaan in delen, tegelijk

VRAAG_PROMPT = (
    "Je helpt een recruiter zoeken in kandidaten die al gevonden zijn voor een vacature. Beantwoord de vraag van de recruiter "
    "met ALLEEN de profielen hieronder; verzin niets. Kies alleen kandidaten die echt aan de vraag voldoen: liever een paar "
    "goede dan veel twijfelachtige. Elke kandidaat heeft een id.\n"
    "JSON: {\"antwoord\": max 2 zinnen Nederlands, \"kandidaten\": [{\"id\": int, \"relevantie\": 1-10, \"uitleg\": max 15 "
    "woorden Nederlands, concreet bewijs uit het profiel}]} (beste eerst; [] als niemand past)"
)


def vraag(z: dict, kandidaten: list[dict], vraag_tekst: str) -> dict:
    """Vrije vraag over de gevonden kandidaten ('wie werkt bij de overheid en kent SAS?').
    Geeft {"antwoord", "kandidaten": [{"id", "relevantie", "uitleg"}]}, beste eerst. Geen namen naar het model."""
    from concurrent.futures import ThreadPoolExecutor

    def blok(lijst: list[dict]) -> dict:
        profielen = [{"id": k["id"], "score": k.get("score"), **_geminimaliseerd(k, kort=True)} for k in lijst]
        return _json_chat(VRAAG_PROMPT, json.dumps({"vacature": z.get("titel"), "vraag": vraag_tekst, "kandidaten": profielen},
                                                   ensure_ascii=False), slim=True)

    blokken = [kandidaten[i:i + VRAAG_BLOK] for i in range(0, len(kandidaten), VRAAG_BLOK)]
    if not blokken:
        return {"antwoord": "Er zijn nog geen beoordeelde kandidaten.", "kandidaten": []}
    with ThreadPoolExecutor(max_workers=min(len(blokken), config.AI_PARALLEL)) as ex:
        antwoorden = list(ex.map(blok, blokken))
    geldig = {k["id"] for k in kandidaten}
    gevonden: dict[int, dict] = {}
    for data in antwoorden:
        for m in data.get("kandidaten") or []:
            try:
                kid, relevantie = int(m.get("id")), int(m.get("relevantie") or 0)
            except (TypeError, ValueError, AttributeError):
                continue
            if kid in geldig and kid not in gevonden:
                gevonden[kid] = {"id": kid, "relevantie": max(0, min(10, relevantie)), "uitleg": str(m.get("uitleg") or "")}
    lijst = sorted(gevonden.values(), key=lambda m: -m["relevantie"])  # stabiel: binnen gelijke relevantie de volgorde van de AI
    antwoord = (antwoorden[0].get("antwoord") or "") if len(blokken) == 1 else ""
    return {"antwoord": antwoord or f"{len(lijst)} van de {len(kandidaten)} kandidaten passen bij je vraag.", "kandidaten": lijst}


def mail(k: dict, z: dict, taal: str, toon: str) -> tuple[str, str]:
    data = _json_chat(
        f"Schrijf een korte, persoonlijke benaderingsmail (max 130 woorden) namens een recruiter van {config.ORGANISATIE} "
        f"({config.ORGANISATIE_VOLUIT}). Gebruik alleen feiten uit het profiel en noem één concreet detail. "
        f"Placeholders: [regio], [aanbod]. Ondertekening: '[Naam recruiter]\\n{config.ORGANISATIE}'. "
        "Vermeld eerlijk waar je de kandidaat vond (kandidaat.gevonden_via). "
        f"BELANGRIJK: schrijf onderwerp en tekst volledig in het {TAAL.get(taal, 'Engels')}, ook als het profiel in een andere taal is. "
        "Antwoord als JSON: {\"onderwerp\", \"tekst\"}.",
        json.dumps({
            "vacature": {"titel": z.get("titel"), "samenvatting": (z.get("zoekplan") or {}).get("samenvatting")},
            "kandidaat": _geminimaliseerd(k),
            "taal": TAAL.get(taal, "Engels"),
            "toon": "persoonlijk" if toon == "pers" else "formeel",
        }, ensure_ascii=False),
        temperatuur=0.7,
    )
    return data.get("onderwerp", ""), data.get("tekst", "")
