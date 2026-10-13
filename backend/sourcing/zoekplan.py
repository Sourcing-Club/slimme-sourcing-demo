"""Het zoekplan: wat de tool uit een vacaturetekst haalt en waarmee de bronnen zoeken.

{
  "titel": "Dierenarts keuringen",
  "samenvatting": "…",
  "ervaring": "start" | "ervaren" | "senior",
  "functietitels": ["official veterinarian", "Amtstierarzt", "lekarz weterynarii", …],   # alle talen
  "functietitels_en": ["official veterinarian", "meat inspector"],                       # Engels
  "trefwoorden": ["meat inspection", "food safety", …],
  "eisen": ["…"], "wensen": ["…"],
  "talen": ["Engels"],                    # vereiste werktalen (Nederlandse namen)
  "landen": ["PL", "RO"],                  # leeg = heel Europa
  "onderzoeksonderwerpen": ["meat inspection", …],   # voor OpenAlex; leeg = geen publicerend beroep
  "github": ['"data engineer" in:bio'],             # leeg = geen technische functie
  "web": [{"land": "PL", "q": '("lekarz weterynarii" OR …)'}, {"land": "", "q": "…"}],
}
"""
from __future__ import annotations

import re

from sourcing import landen, scoring

ERVARING = ("start", "ervaren", "senior")


def _lijst(v, maximum: int, lengte: int = 120) -> list[str]:
    if isinstance(v, str):
        v = [v]
    uit = []
    for x in v or []:
        s = str(x).strip()
        if s and len(s) <= lengte and s.lower() not in (u.lower() for u in uit):
            uit.append(s)
    return uit[:maximum]


def normaliseer(data: dict) -> dict:
    web = []
    for v in data.get("web") or []:
        if isinstance(v, str):
            v = {"land": "", "q": v}
        q = re.sub(r"\bsite:\S+", "", str(v.get("q") or "")).strip()
        if q:
            web.append({"land": landen.code(v.get("land")) or "", "q": q[:300]})
    ervaring = str(data.get("ervaring") or "ervaren").lower()
    return {
        "titel": str(data.get("titel") or "").strip()[:120],
        "samenvatting": str(data.get("samenvatting") or "").strip()[:600],
        "ervaring": ervaring if ervaring in ERVARING else "ervaren",
        "functietitels": _lijst(data.get("functietitels"), 30, 80),
        "functietitels_en": _lijst(data.get("functietitels_en"), 8, 80),
        "trefwoorden": _lijst(data.get("trefwoorden"), 20, 60),
        "eisen": _lijst(data.get("eisen"), 10, 140),
        "wensen": _lijst(data.get("wensen"), 10, 140),
        "talen": _lijst(data.get("talen"), 6, 30),
        "landen": landen.normaliseer(data.get("landen")),
        "onderzoeksonderwerpen": _lijst(data.get("onderzoeksonderwerpen"), 8, 80),
        "github": _lijst(data.get("github"), 6, 200),
        "web": web[:40],
    }


def regels(tekst: str, titel: str = "") -> dict:
    """Zoekplan zonder AI: simpel, maar het werkt."""
    regels_ = [r.strip(" -•*\t#") for r in (tekst or "").splitlines() if r.strip()]
    titel = titel.strip() or next((r for r in regels_ if 3 <= len(r) <= 80), "Vacature")
    laag = (tekst or "").lower()
    technisch = re.search(r"\b(developer|engineer|python|java|sql|data scien|software|devops|cloud)\b", laag)
    talen = [naam for alias, naam in scoring.TALEN_ALIAS.items() if re.search(rf"\b{alias}\b", laag)]
    return normaliseer({
        "titel": titel,
        "samenvatting": "",
        "ervaring": "senior" if "senior" in laag else ("start" if re.search(r"starter|junior|afgestudeerd", laag) else "ervaren"),
        "functietitels": [titel],
        "functietitels_en": [titel],
        "trefwoorden": [],
        "eisen": scoring.eisen_uit_tekst(tekst),
        "wensen": [],
        "talen": list(dict.fromkeys(talen)),
        "landen": [],
        "onderzoeksonderwerpen": [],
        "github": [f'"{titel}" in:bio'] if technisch else [],
        "web": [{"land": "", "q": f'"{titel}"'}],
    })
