"""Van vacature naar zoekprofiel, met regels (besluit 9 in docs/plannen/issam-zoekbackend.md).

De vacature komt als tekst of als bestand (services/vacancy_file.py). Zonder AI halen we eruit:
- de titel: na 'Functie:' of 'Vacature:', anders de eerste regel die op een titel lijkt;
- de functie waarop de bronnen zoeken: de titel zonder '(36 uur)' en zonder wat na ' - ' of ' bij ' komt;
- de eisen onder kopjes als 'Wat vragen wij' en 'Functie-eisen', met het soort eis en of het een pré is;
- het opleidingsniveau (mbo, hbo, wo) en certificaten zoals BOA.

Werkt het best bij de vaste opbouw van Werken voor Nederland. In stap 2 komt een lokaal taalmodel (Ollama) erbij;
de regels blijven dan de terugval. De vacaturetekst zelf bewaren en loggen we nooit: er kan een contactpersoon in
staan. Daarom halen we ook e-mailadressen, telefoonnummers en links uit alles wat we eruit overnemen.
"""

import re
from typing import Literal

from app.schemas.vacancies import EducationLevel, RequirementKind, VacancyProfile, VacancyRequirement

MAX_REQUIREMENTS = 20
MAX_LABEL = 300
NO_TITLE = "Zet de functietitel bovenaan de vacature, of na 'Functie:'."

Section = Literal["requirements", "nice", "other"]


class VacancyTextError(ValueError):
    """Uit de tekst valt geen zoekprofiel te halen. De melding is voor de gebruiker."""


# ---------- tekst opschonen ----------

# Opsommingstekens aan het begin van een regel, ook zoals ze uit een pdf komen ( en ).
_BULLET = re.compile(r"^(?:[•·▪■□○◦►‣⁃\-–—*✓✔→]+|\d{1,2}[.)]|[a-z][.)])\s+")
_EMAIL = re.compile(r"\S+@\S+\.\w+")
_PHONE = re.compile(r"(?:\+31|0031|\b0)(?:[\s-]?\d){9}\b")
_URL = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)


def clean_lines(text: str) -> list[str]:
    """Regels zonder opsommingstekens en dubbele spaties; lege regels vallen weg."""
    lines = []
    for raw in text.splitlines():
        line = _BULLET.sub("", " ".join(raw.split()))
        if line:
            lines.append(line)
    return lines


def _scrub(text: str) -> str:
    """Zonder e-mailadressen, telefoonnummers en links (bijv. van een contactpersoon)."""
    for pattern in (_EMAIL, _PHONE, _URL):
        text = pattern.sub("", text)
    return " ".join(text.split()).strip(" ,;:-")


# ---------- titel ----------

# 'Functie: Inspecteur natuur', 'Vacature - Dierenarts'. Niet 'Functie-eisen' (streepje zonder spaties).
_TITLE_LABEL = re.compile(
    r"^(?:vacature(?:titel)?|functie(?:titel|naam)?|job ?title|vacancy|job)(?:\s*:\s*|\s+[-–—]\s+)(?P<title>\S.*)$",
    re.IGNORECASE,
)
_NOT_A_TITLE = re.compile(
    r"^(?:vacatures?|vacature ?(?:details|informatie)|home|terug(?: naar .*)?|delen|deel (?:deze )?vacature|"
    r"solliciteer.*|reageer.*|bewaar.*|print.*|werken (?:bij|voor) .*|nederlandse voedsel- en warenautoriteit|nvwa)$",
    re.IGNORECASE,
)
# Velden van Werken voor Nederland, bijv. 'Opleidingsniveau: HBO', 'Uren 36' of alleen 'Standplaats'.
_FIELD_NAMES = (
    r"opleidingsniveau|salaris(?:indicatie)?|(?:functie)?schaal|uren(?: per week)?|dienstverband|locatie|standplaats|"
    r"plaats|vakgebied|reageren voor|sluitingsdatum|vacaturenummer|plaatsingsdatum|contractduur|werkervaring"
)
_FIELD = re.compile(rf"^(?:{_FIELD_NAMES})(?:\s*:.*|\s+[\d€].*)?$", re.IGNORECASE)
_EDUCATION_FIELD = re.compile(r"^opleidingsniveau\s*:?\s*(?P<value>.*)$", re.IGNORECASE)


def vacancy_title(text: str) -> str:
    """De titel van de vacature (max. 200 tekens), of leeg als er geen tekst is."""
    return _scrub(_find_title(clean_lines(text)))[:200].strip()


def _find_title(lines: list[str]) -> str:
    for line in lines[:30]:
        if match := _TITLE_LABEL.match(line):
            return match["title"]
    after_field = False
    for line in lines[:15]:
        # Staat een veld als 'Standplaats' alleen op een regel, dan is de volgende regel de waarde, geen titel.
        if not after_field and _looks_like_title(line):
            return line
        after_field = bool(_FIELD.match(line)) and ":" not in line
    return lines[0] if lines else ""


def _looks_like_title(line: str) -> bool:
    words = line.split()
    return (
        0 < len(words) <= 15
        and len(line) <= 150
        and any(char.isalpha() for char in line)
        and not line.endswith((".", ":", "?", "!"))
        and "€" not in line
        and not _URL.search(line)
        and not _NOT_A_TITLE.match(line)
        and not _FIELD.match(line)
        and not _EDUCATION_FIELD.match(line)
        and _section(line) is None
    )


_BRACKETS = re.compile(r"\s*[(\[][^)\]]*[)\]]")
# Na ' - ', ' | ' of ' bij ' staat vaak de organisatie of de plaats; die horen niet in de zoekterm.
_REST = re.compile(r"\s+[-–—|·]\s+|\s+(?:bij|at)\s+", re.IGNORECASE)


def search_term(title: str) -> str:
    """De functietitel om op te zoeken: zonder tekst tussen haakjes ('(36 uur)', '(m/v/x)') en zonder wat na ' - '
    of ' bij ' komt. Max. 100 tekens."""
    term = _REST.split(_BRACKETS.sub("", title), maxsplit=1)[0]
    return " ".join(term.split())[:100].strip(" ,.:;")


# ---------- kopjes en eisen ----------

_REQUIREMENT_HEADINGS = (
    "wat vragen wij",
    "wat vragen we",
    "wat wij vragen",
    "wat we vragen",
    "functie-eisen",
    "functie eisen",
    "functievereisten",
    "eisen",
    "vereisten",
    "wat breng je mee",
    "wat breng jij mee",
    "wat neem je mee",
    "wat neem jij mee",
    "wat heb je nodig",
    "wat heb jij nodig",
    "jouw profiel",
    "je profiel",
    "profiel",
    "wie ben jij",
    "wie ben je",
    "wie zoeken wij",
    "wie zoeken we",
    "wat verwachten wij",
    "wat verwachten we",
    "kwalificaties",
    "jouw kwalificaties",
    "requirements",
    "your profile",
    "what you bring",
    "what we ask",
)
_NICE_HEADINGS = ("pluspunten", "pré", "pre", "een pré", "wenselijk", "nice to have", "bonuspunten")
_OTHER_HEADINGS = (
    "wat ga je doen",
    "wat ga jij doen",
    "functieomschrijving",
    "functiebeschrijving",
    "over de functie",
    "de functie",
    "taken",
    "wat bieden wij",
    "wat bieden we",
    "wat wij bieden",
    "wat we bieden",
    "arbeidsvoorwaarden",
    "wat krijg je",
    "wat krijg je ervoor terug",
    "waar ga je werken",
    "waar ga jij werken",
    "over de organisatie",
    "over ons",
    "over de nvwa",
    "de organisatie",
    "organisatie",
    "het team",
    "jouw team",
    "je team",
    "wie zijn wij",
    "bijzonderheden",
    "sollicitatie",
    "solliciteren",
    "sollicitatieprocedure",
    "procedure",
    "meer informatie",
    "informatie",
    "contact",
    "interesse",
    "vragen",
    "aanbod",
    "salaris",
    "standplaats",
    "vacature informatie",
    "vacaturedetails",
    "about us",
    "what we offer",
    "responsibilities",
)
_HEADINGS: dict[str, Section] = {
    **{heading: "other" for heading in _OTHER_HEADINGS},
    **{heading: "nice" for heading in _NICE_HEADINGS},
    **{heading: "requirements" for heading in _REQUIREMENT_HEADINGS},
}


def _section(line: str) -> Section | None:
    """Is de regel een kopje, en zo ja van welk soort deel?

    Een onbekende vraag met een vraagwoord ('Waarom de NVWA?') is ook een kopje. Een ja/nee-vraag ('Ben jij een
    teamspeler?') niet: die staat vaak tussen de eisen.
    """
    key = " ".join(line.lower().rstrip("?:!. ").split())
    if not key or len(key.split()) > 8:
        return None
    if key in _HEADINGS:
        return _HEADINGS[key]
    # 'Wat vragen wij van jou?' begint met een bekend kopje van meer woorden.
    for heading, section in _HEADINGS.items():
        if " " in heading and key.startswith(heading + " "):
            return section
    return "other" if line.rstrip().endswith("?") and key.split()[0] in _QUESTION_WORDS else None


_QUESTION_WORDS = frozenset({"wat", "waar", "wie", "hoe", "waarom", "wanneer", "welke"})


# Een zin begint na een punt met een hoofdletter; een puntkomma scheidt ook ('… opleiding; een master is een pré').
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý0-9])|;\s+")
_NICE = re.compile(
    r"\b(?:pré|pre|pluspunt|bij voorkeur|is een plus|een plus|strekt tot aanbeveling|liefst|wenselijk|nice to have)\b",
    re.IGNORECASE,
)
_KINDS: tuple[tuple[RequirementKind, re.Pattern[str]], ...] = (
    (
        "certification",
        re.compile(r"\bboa\b|opsporingsambtenaar|\bvca\b|certifica|rijbewijs|bevoegdheid|big[- ]registratie", re.I),
    ),
    (
        "education",
        re.compile(
            r"\b(?:mbo|hbo|wo|bachelor|master|bsc|msc|phd)\b|opleiding|diploma|afgestudeerd|universit|hogeschool|"
            r"denkniveau|studie",
            re.I,
        ),
    ),
    ("experience", re.compile(r"ervaring|\b\d+\s*(?:jaar|jr)\b|years? of experience", re.I)),
    (
        "skill",
        re.compile(
            r"kennis|vaardig|communic|analytisch|zelfstandig|samenwerk|beheers|\bengels\b|\bduits\b|\bfrans\b|"
            r"nederlandse taal|stressbestendig|flexibel|nauwkeurig|klantgericht|overtuigingskracht|integer",
            re.I,
        ),
    ),
)


def _requirements(lines: list[str]) -> list[VacancyRequirement]:
    """Elke regel (of zin) onder een kopje met eisen. Een regel die eindigt op ':' is een inleiding."""
    requirements: list[VacancyRequirement] = []
    section: Section | None = None
    for line in lines:
        if (heading := _section(line)) is not None:
            section = heading
            continue
        if section not in ("requirements", "nice") or line.endswith(":"):
            continue
        for sentence in _SENTENCE.split(line):
            label = _label(sentence)
            if not label:
                continue
            must_have = section == "requirements" and not _NICE.search(label)
            requirements.append(VacancyRequirement(label=label, kind=_kind(label), must_have=must_have))
            if len(requirements) == MAX_REQUIREMENTS:
                return requirements
    return requirements


def _label(text: str) -> str:
    label = _scrub(_BULLET.sub("", text.strip()))
    if len(label) > MAX_LABEL:
        label = label[: MAX_LABEL - 1].rsplit(" ", 1)[0] + "…"
    return label if len(label) >= 3 and any(char.isalpha() for char in label) else ""


def _kind(label: str) -> RequirementKind:
    return next((kind for kind, pattern in _KINDS if pattern.search(label)), "other")


# ---------- opleidingsniveau en certificaten ----------

# Van laag naar hoog: het laagste genoemde niveau is de eis ('hbo of wo' = minimaal hbo).
_LEVELS: tuple[tuple[EducationLevel, re.Pattern[str]], ...] = (
    ("mbo", re.compile(r"\bmbo\b", re.I)),
    ("hbo", re.compile(r"\bhbo\b|\bbachelor\b|hogeschool", re.I)),
    ("wo", re.compile(r"\bwo\b|\bmaster\b|universit|wetenschappelijk|academisch", re.I)),
)
_CERTIFICATES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Groene BOA", re.compile(r"groene\s+boa", re.I)),
    ("BOA", re.compile(r"\bboa\b|buitengewoon opsporingsambtenaar", re.I)),
    ("VCA", re.compile(r"\bvca\b", re.I)),
    ("BIG-registratie", re.compile(r"big[- ]registratie", re.I)),
)


def _education_level(texts: list[str]) -> EducationLevel | None:
    return next((level for level, pattern in _LEVELS if any(pattern.search(text) for text in texts)), None)


def _certificates(texts: list[str]) -> list[str]:
    found = [name for name, pattern in _CERTIFICATES if any(pattern.search(text) for text in texts)]
    # 'Groene BOA' is preciezer dan 'BOA'.
    return [name for name in found if not (name == "BOA" and "Groene BOA" in found)]


def _education_fields(lines: list[str]) -> list[str]:
    """De waarde van 'Opleidingsniveau', ook als die op de volgende regel staat."""
    values = []
    for index, line in enumerate(lines):
        if match := _EDUCATION_FIELD.match(line):
            value = match["value"] or (lines[index + 1] if index + 1 < len(lines) else "")
            values.append(value)
    return values


# ---------- alles samen ----------


def analyze_text(text: str) -> VacancyProfile:
    """Het zoekprofiel uit de tekst van een vacature. Gooit VacancyTextError als er geen functietitel in staat."""
    lines = clean_lines(text)
    title = _scrub(_find_title(lines))[:200].strip()
    job_title = search_term(title)
    if len(job_title) < 2:
        raise VacancyTextError(NO_TITLE)
    requirements = _requirements(lines)
    must_haves = [requirement for requirement in requirements if requirement.must_have]
    education = _education_fields(lines) + [r.label for r in must_haves if r.kind == "education"]
    return VacancyProfile(
        vacancy_title=title,
        job_title=job_title,
        keywords=_certificates([requirement.label for requirement in must_haves]),
        requirements=requirements,
        education_level=_education_level(education),
    )
