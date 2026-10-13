"""Europese landen: ISO-code, Nederlandse naam, Engelse naam en regio.

Zoekopdrachten slaan landen op als ISO-codes. Kandidaten krijgen de
Nederlandse naam (voor weergave en mailtaal).
"""
from __future__ import annotations

# (iso, nederlands, engels, regio, eu-lidstaat)
LANDEN: list[tuple[str, str, str, str, bool]] = [
    ("NL", "Nederland", "Netherlands", "West", True),
    ("BE", "België", "Belgium", "West", True),
    ("LU", "Luxemburg", "Luxembourg", "West", True),
    ("FR", "Frankrijk", "France", "West", True),
    ("IE", "Ierland", "Ireland", "West", True),
    ("GB", "Verenigd Koninkrijk", "United Kingdom", "West", False),
    ("DE", "Duitsland", "Germany", "Centraal", True),
    ("AT", "Oostenrijk", "Austria", "Centraal", True),
    ("CH", "Zwitserland", "Switzerland", "Centraal", False),
    ("LI", "Liechtenstein", "Liechtenstein", "Centraal", False),
    ("PL", "Polen", "Poland", "Centraal", True),
    ("CZ", "Tsjechië", "Czechia", "Centraal", True),
    ("SK", "Slowakije", "Slovakia", "Centraal", True),
    ("HU", "Hongarije", "Hungary", "Centraal", True),
    ("SI", "Slovenië", "Slovenia", "Centraal", True),
    ("DK", "Denemarken", "Denmark", "Noord", True),
    ("SE", "Zweden", "Sweden", "Noord", True),
    ("NO", "Noorwegen", "Norway", "Noord", False),
    ("FI", "Finland", "Finland", "Noord", True),
    ("IS", "IJsland", "Iceland", "Noord", False),
    ("EE", "Estland", "Estonia", "Noord", True),
    ("LV", "Letland", "Latvia", "Noord", True),
    ("LT", "Litouwen", "Lithuania", "Noord", True),
    ("ES", "Spanje", "Spain", "Zuid", True),
    ("PT", "Portugal", "Portugal", "Zuid", True),
    ("IT", "Italië", "Italy", "Zuid", True),
    ("MT", "Malta", "Malta", "Zuid", True),
    ("GR", "Griekenland", "Greece", "Zuid", True),
    ("CY", "Cyprus", "Cyprus", "Zuid", True),
    ("HR", "Kroatië", "Croatia", "Zuidoost", True),
    ("RO", "Roemenië", "Romania", "Zuidoost", True),
    ("BG", "Bulgarije", "Bulgaria", "Zuidoost", True),
    ("RS", "Servië", "Serbia", "Zuidoost", False),
    ("BA", "Bosnië en Herzegovina", "Bosnia and Herzegovina", "Zuidoost", False),
    ("ME", "Montenegro", "Montenegro", "Zuidoost", False),
    ("MK", "Noord-Macedonië", "North Macedonia", "Zuidoost", False),
    ("AL", "Albanië", "Albania", "Zuidoost", False),
    ("UA", "Oekraïne", "Ukraine", "Oost", False),
    ("MD", "Moldavië", "Moldova", "Oost", False),
]

CODES = [l[0] for l in LANDEN]
_NAAR_NL = {l[0]: l[1] for l in LANDEN}
_NAAR_EN = {l[0]: l[2] for l in LANDEN}
_VAN_NAAM = {n.lower(): l[0] for l in LANDEN for n in (l[1], l[2])}
# Grote landen eerst: bronnen die per land zoeken, beginnen daar.
GROOTTE = ["DE", "GB", "FR", "IT", "ES", "PL", "NL", "UA", "RO", "BE", "SE", "PT", "CZ", "GR", "AT", "CH", "HU",
           "DK", "FI", "NO", "IE", "SK", "BG", "RS", "HR", "LT", "SI", "LV", "EE", "BA", "AL", "MK", "MD", "CY",
           "LU", "MT", "ME", "IS", "LI"]


def naam(code: str | None) -> str | None:
    return _NAAR_NL.get((code or "").upper())


def engels(code: str) -> str:
    return _NAAR_EN.get(code.upper(), code)


def code(waarde: str | None) -> str | None:
    """ISO-code uit een code of een (Nederlandse/Engelse) landnaam."""
    if not waarde:
        return None
    w = waarde.strip()
    if w.upper() in _NAAR_NL:
        return w.upper()
    return _VAN_NAAM.get(w.lower())


def normaliseer(waarden: list[str] | None) -> list[str]:
    """Lijst met codes/namen -> geldige ISO-codes. Leeg betekent heel Europa."""
    return list(dict.fromkeys(c for c in (code(w) for w in waarden or []) if c))


def of_alle(codes: list[str] | None) -> list[str]:
    """Gekozen landen, of alle landen (grootste eerst) als er niets gekozen is."""
    gekozen = normaliseer(codes)
    return sorted(gekozen, key=GROOTTE.index) if gekozen else list(GROOTTE)


# Waar een werktaal (veel) gesproken wordt. Engels ontbreekt bewust: dat spreken professionals overal.
TAAL_LANDEN = {
    "Nederlands": ["NL", "BE"], "Duits": ["DE", "AT", "CH", "LU", "LI"], "Frans": ["FR", "BE", "CH", "LU"],
    "Spaans": ["ES"], "Portugees": ["PT"], "Italiaans": ["IT", "CH"], "Pools": ["PL"], "Roemeens": ["RO", "MD"],
    "Zweeds": ["SE", "FI"], "Deens": ["DK"], "Noors": ["NO"], "Fins": ["FI"], "Grieks": ["GR", "CY"],
    "Tsjechisch": ["CZ"], "Slowaaks": ["SK"], "Hongaars": ["HU"], "Kroatisch": ["HR", "BA"], "Servisch": ["RS", "BA", "ME"],
    "Sloveens": ["SI"], "Bulgaars": ["BG"], "Ests": ["EE"], "Lets": ["LV"], "Litouws": ["LT"], "Oekraïens": ["UA"],
}


def op_taal(codes: list[str], talen: list[str] | None) -> list[str]:
    """Landen waar een van de werktalen gesproken wordt eerst; verder blijft de volgorde gelijk."""
    voorkeur = {c for t in talen or [] for c in TAAL_LANDEN.get(t.strip().capitalize(), [])}
    return sorted(codes, key=lambda c: c not in voorkeur)


def lijst() -> list[dict]:
    return [{"code": c, "naam": n, "engels": e, "regio": r, "eu": eu} for c, n, e, r, eu in LANDEN]
