"""Van vacature naar zoekterm (besluit 8 in docs/plannen/issam-zoekbackend.md).

Scherm 3 stuurt alleen de vacature, de regio en de zoekmethoden. Zonder AI halen we de functietitel uit de eerste
regel van de vacature, net zoals kandidaten_bulk.py op functietitels zocht. Later kunnen er velden op scherm 3 komen.
"""

import re

_PREFIX = re.compile(r"^(?:vacature|vacancy|functie|job)\s*[:\-–—]\s*", re.IGNORECASE)
_BRACKETS = re.compile(r"\s*[(\[][^)\]]*[)\]]")
# Na ' - ', ' | ' of ' bij ' staat vaak de organisatie of de plaats; die horen niet in de zoekterm.
_REST = re.compile(r"\s+[-–—|·]\s+|\s+(?:bij|at)\s+", re.IGNORECASE)


def vacancy_title(text: str) -> str:
    """De eerste regel met tekst, zonder 'Vacature:' ervoor. Max. 200 tekens; leeg als er geen tekst is."""
    for line in text.splitlines():
        line = " ".join(line.split())
        if line:
            return _PREFIX.sub("", line)[:200].strip()
    return ""


def search_term(title: str) -> str:
    """De functietitel om op te zoeken: zonder tekst tussen haakjes ('(36 uur)', '(m/v/x)') en zonder wat na ' - '
    of ' bij ' komt. Max. 100 tekens."""
    term = _REST.split(_BRACKETS.sub("", title), maxsplit=1)[0]
    return " ".join(term.split())[:100].strip(" ,.:;")
