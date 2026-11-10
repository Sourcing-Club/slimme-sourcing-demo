"""Gedeelde hulp om profielen uit bronnen te verwerken: titels, links en sleutels om dubbelen te herkennen."""

import re
from urllib.parse import unquote, urlsplit

# Labels in `details` die meer bronnen gebruiken. De CSV-export geeft ze een eigen kolom (services/export.py).
EDUCATION = "Opleiding"
EARLIER_ROLES = "Eerdere functies"

_LINKEDIN_SUFFIX = re.compile(r"\s*[|·]\s*LinkedIn.*$", re.IGNORECASE)
_TRAILING_ELLIPSIS = re.compile(r"\s*(?:\.\.\.|…)$")
_TITLE_SEPARATOR = re.compile(r"\s+[-–—]\s+")
_HTML_TAG = re.compile(r"<[^>]+>")
_WHITESPACE = re.compile(r"\s+")


def plain_text(text: str | None) -> str:
    """Zonder HTML-tags en met gewone spaties. De frontend toont het toch als platte tekst (SafeText)."""
    return _WHITESPACE.sub(" ", strip_tags(text)).strip()


def strip_tags(text: str | None) -> str:
    return _HTML_TAG.sub("", text or "")


def split_title(title: str | None) -> tuple[str, str, str]:
    """'Jan Jansen - Inspecteur - NVWA | LinkedIn' -> ('Jan Jansen', 'Inspecteur', 'NVWA').

    Zoals ontleed() in linkedin_zoeken.py en uit_titel() in exa_zoeken.py.
    """
    text = _LINKEDIN_SUFFIX.sub("", plain_text(title)).strip()
    text = _TRAILING_ELLIPSIS.sub("", text)
    parts = [part.strip() for part in _TITLE_SEPARATOR.split(text) if part.strip()]
    return (parts[0] if parts else ""), (parts[1] if len(parts) > 1 else ""), " - ".join(parts[2:])


def clean_url(url: str | None) -> str:
    """Zonder querystring, anker en '/' aan het eind, en altijd https (de frontend toont alleen https-links)."""
    url = (url or "").split("#")[0].split("?")[0].rstrip("/")
    return "https://" + url.removeprefix("http://") if url.startswith("http://") else url


def profile_key(url: str | None) -> str | None:
    """Sleutel om hetzelfde LinkedIn-profiel te herkennen, los van subdomein (nl., www.) en hoofdletters.

    Zoals kandidaten_bulk.py: de 'slug' na /in/. None als het geen persoonlijk LinkedIn-profiel is
    (bedrijfspagina, vacature, bericht) of geen LinkedIn-link.
    """
    parts = urlsplit(url or "")
    host = (parts.hostname or "").lower()
    if parts.scheme not in ("http", "https") or not (host == "linkedin.com" or host.endswith(".linkedin.com")):
        return None
    segments = [unquote(segment) for segment in parts.path.split("/") if segment]
    if len(segments) < 2 or segments[0].lower() not in ("in", "pub"):
        return None
    kind = segments[0].lower()
    identifier = segments[1] if kind == "in" else "/".join(segments[1:])
    return f"linkedin:{kind}/{identifier.casefold()}"


def url_key(url: str | None) -> str:
    """Sleutel voor elke profiellink: bij LinkedIn de slug, anders domein (zonder www.) en pad."""
    if key := profile_key(url):
        return key
    parts = urlsplit(clean_url(url))
    host = (parts.hostname or "").lower().removeprefix("www.")
    return f"{host}{unquote(parts.path)}".casefold()
