"""De tekst van een vacature op werkenvoornederland.nl ophalen (de vacaturesite van de NVWA).

Alleen links naar een vacature op werkenvoornederland.nl: de backend haalt geen willekeurige pagina's op. De pagina
staat zonder JavaScript in de HTML. We halen alles eruit behalve scripts, stijlen, menu's, de footer en de
cookiemelding; het taalmodel (app/ai/vacancy.py) haalt daar zelf de eisen en zoektermen uit.
"""

from html.parser import HTMLParser
from urllib.parse import urlsplit

import httpx2

from app.services.http import send_with_retry
from app.services.rate_limit import ServiceLimiter

ALLOWED_HOSTS = frozenset({"werkenvoornederland.nl", "www.werkenvoornederland.nl"})
TIMEOUT_SECONDS = 30.0

ONLY_WERKEN_VOOR_NEDERLAND = (
    "Alleen een link naar een vacature op werkenvoornederland.nl kan de backend lezen, bijv. "
    "https://www.werkenvoornederland.nl/vacatures/… Plak anders de tekst of kies een bestand."
)


class VacancyPageError(Exception):
    """De pagina kan niet gelezen worden. `status` en `detail` gaan zo naar de gebruiker (problem+json)."""

    def __init__(self, status: int, detail: str, reason: str, title: str | None = None) -> None:
        super().__init__(detail)
        self.status = status
        self.detail = detail
        self.title = title
        # Korte reden bij het veld vacancyUrl (invalidParams).
        self.reason = reason


def check_vacancy_url(url: str) -> str:
    """De link als hij naar een vacature op werkenvoornederland.nl wijst; anders VacancyPageError (422)."""
    url = url.strip()
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise VacancyPageError(422, ONLY_WERKEN_VOOR_NEDERLAND, "geen geldige link") from None
    if (
        parts.scheme not in ("https", "http")
        or (parts.hostname or "").lower() not in ALLOWED_HOSTS
        or parts.username is not None
        or port not in (None, 80, 443)
        or not parts.path.startswith("/vacatures/")
        or parts.path.rstrip("/") == "/vacatures"
    ):
        raise VacancyPageError(422, ONLY_WERKEN_VOOR_NEDERLAND, "geen vacature op werkenvoornederland.nl")
    # Altijd via https, ook als iemand http:// plakt.
    return parts._replace(scheme="https", netloc=parts.hostname or "").geturl()


async def fetch_vacancy_page(http: httpx2.AsyncClient, limiter: ServiceLimiter, url: str) -> str:
    """De tekst van de vacaturepagina. Gooit VacancyPageError met een Nederlandse melding als dat niet lukt."""
    request = http.build_request("GET", check_vacancy_url(url), timeout=TIMEOUT_SECONDS)
    try:
        response = await send_with_retry(http, limiter, request)
    except httpx2.TimeoutException:
        raise VacancyPageError(
            502, "werkenvoornederland.nl gaf niet op tijd antwoord. Probeer het opnieuw.", "te traag", _NOT_REACHED
        ) from None
    except httpx2.TransportError:
        raise VacancyPageError(
            502, "Kan werkenvoornederland.nl niet bereiken. Probeer het opnieuw.", "niet bereikbaar", _NOT_REACHED
        ) from None
    if response.status_code in (404, 410):
        raise VacancyPageError(422, "Deze vacature bestaat niet (meer) op werkenvoornederland.nl.", "niet gevonden")
    if response.status_code != 200:
        raise VacancyPageError(
            502,
            f"werkenvoornederland.nl gaf een fout (HTTP {response.status_code}). Probeer het opnieuw.",
            "fout van de site",
            _NOT_REACHED,
        )
    text = page_text(response.text)
    if not text:
        raise VacancyPageError(422, "Op deze pagina staat geen tekst. Plak de tekst van de vacature.", "geen tekst")
    return text


_NOT_REACHED = "De vacature kon niet worden opgehaald"


# ---------- HTML naar tekst ----------

# Hiervan nemen we niets mee (met alles wat erin staat).
_SKIP = frozenset({"script", "style", "noscript", "svg", "template", "iframe", "nav", "footer"})
# Elementen zonder eindtag.
_VOID = frozenset(
    {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
)
# Na deze elementen begint een nieuwe regel.
_BLOCK = frozenset(
    {
        "address", "article", "aside", "blockquote", "br", "dd", "div", "dl", "dt", "fieldset", "figcaption",
        "figure", "form", "h1", "h2", "h3", "h4", "h5", "h6", "header", "hr", "li", "main", "ol", "p", "pre",
        "section", "table", "td", "th", "title", "tr", "ul",
    }
)  # fmt: skip


class _TextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        # Het element dat we overslaan, en hoe diep we erin zitten (0 = we slaan niets over). We tellen alleen
        # hetzelfde soort element: een <li> of <p> zonder eindtag erbinnen bederft de telling dan niet.
        self._skip_tag = ""
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._skip_depth:
            if tag == self._skip_tag:
                self._skip_depth += 1
        elif tag in _VOID:
            if tag in _BLOCK:
                self.parts.append("\n")
        elif tag in _SKIP or _is_cookie_notice(attrs):
            self._skip_tag, self._skip_depth = tag, 1
            self.parts.append("\n")
        elif tag in _BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if self._skip_depth:
            if tag == self._skip_tag:
                self._skip_depth -= 1
                if not self._skip_depth:
                    self.parts.append("\n")
        elif tag in _BLOCK:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip_depth:
            self.parts.append(data)


def _is_cookie_notice(attrs: list[tuple[str, str | None]]) -> bool:
    return any(name in ("id", "class") and value and "cookie" in value.lower() for name, value in attrs)


def page_text(html: str) -> str:
    """De leesbare tekst van een pagina: één regel per blok, zonder lege en dubbele regels na elkaar."""
    parser = _TextParser()
    parser.feed(html)
    parser.close()
    lines: list[str] = []
    for raw in "".join(parser.parts).splitlines():
        line = " ".join(raw.split())
        if line and (not lines or lines[-1] != line):
            lines.append(line)
    return "\n".join(lines)
