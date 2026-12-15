"""Een vacature van werkenvoornederland.nl ophalen (services/vacancy_page.py), tegen een nep-netwerk."""

from pathlib import Path

import httpx2
import pytest

from app.services.rate_limit import RateLimiters
from app.services.vacancy_page import VacancyPageError, check_vacancy_url, fetch_vacancy_page, page_text
from tests.helpers import FakeTime

pytestmark = pytest.mark.anyio

URL = "https://www.werkenvoornederland.nl/vacatures/directiesecretaris-NVWA-2026-5774"
PAGE = (Path(__file__).parent / "fixtures" / "vacatures" / "werkenvoornederland.html").read_text(encoding="utf-8")


async def _fetch(handler, url: str = URL) -> str:
    time = FakeTime()
    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http:
        limiter = RateLimiters(clock=time.clock, sleep=time.sleep).get("werkenvoornederland")
        return await fetch_vacancy_page(http, limiter, url)


# ---------- welke links ----------


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (URL, URL),
        (
            "  https://werkenvoornederland.nl/vacatures/dierenarts-NVWA-1  ",
            "https://werkenvoornederland.nl/vacatures/dierenarts-NVWA-1",
        ),
        (
            "http://www.werkenvoornederland.nl/vacatures/x-1?utm=a",
            "https://www.werkenvoornederland.nl/vacatures/x-1?utm=a",
        ),
        ("https://WWW.WerkenVoorNederland.nl/vacatures/x-1", "https://www.werkenvoornederland.nl/vacatures/x-1"),
    ],
)
def test_vacancy_links_of_werken_voor_nederland_are_allowed(url: str, expected: str) -> None:
    assert check_vacancy_url(url) == expected


@pytest.mark.parametrize(
    "url",
    [
        "https://www.werkenbijdeoverheid.example/vacatures/x-1",
        "https://werkenvoornederland.nl.example/vacatures/x-1",
        "https://evil.example/?u=https://www.werkenvoornederland.nl/vacatures/x-1",
        "https://www.werkenvoornederland.nl/organisaties/nvwa",
        "https://www.werkenvoornederland.nl/vacatures",
        "https://www.werkenvoornederland.nl/vacatures/",
        "https://user:pw@www.werkenvoornederland.nl/vacatures/x-1",
        "https://www.werkenvoornederland.nl:8443/vacatures/x-1",
        "ftp://www.werkenvoornederland.nl/vacatures/x-1",
        "file:///etc/passwd",
        "http://127.0.0.1/vacatures/x-1",
        "geen link",
        "https://[::1/vacatures/x",
    ],
)
def test_other_links_are_refused(url: str) -> None:
    with pytest.raises(VacancyPageError) as caught:
        check_vacancy_url(url)

    assert caught.value.status == 422
    assert "werkenvoornederland.nl" in caught.value.detail


# ---------- ophalen ----------


async def test_page_is_fetched_and_becomes_text() -> None:
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, text=PAGE, headers={"content-type": "text/html; charset=utf-8"})

    text = await _fetch(handler)

    assert [str(request.url) for request in requests] == [URL]
    lines = text.splitlines()
    assert lines[0] == "Directiesecretaris | Werken voor Nederland"
    for kept in (
        "Directiesecretaris",
        "Dit ga je doen",
        "Dit vragen wij",
        "WO werk- en denkniveau.",
        "Minimaal 5 jaar ervaring als adviseur of secretaris in een politiek-bestuurlijke omgeving.",
        "Competenties",
        "Samenwerken",
        "Omgevingsbewustzijn",
        "Maximaal € 6.110 bruto per maand",
        "Nederlandse Voedsel- en Warenautoriteit · Utrecht",
    ):
        assert kept in lines, kept
    # Menu, footer, cookiemelding, scripts, stijlen en plaatjes niet.
    for dropped in ("Home", "Organisaties", "Colofon", "Cookies op", "dataLayer", "JobPosting", "color:", "pijl"):
        assert dropped not in text, dropped


@pytest.mark.parametrize(
    ("status", "expected_status", "reason"),
    [
        (404, 422, "niet gevonden"),
        (410, 422, "niet gevonden"),
        (500, 502, "fout van de site"),
        (403, 502, "fout van de site"),
    ],
)
async def test_error_of_the_site_gives_a_dutch_message(status: int, expected_status: int, reason: str) -> None:
    with pytest.raises(VacancyPageError) as caught:
        await _fetch(lambda request: httpx2.Response(status))

    assert (caught.value.status, caught.value.reason) == (expected_status, reason)


async def test_redirect_is_not_followed() -> None:
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(302, headers={"location": "https://evil.example/"})

    with pytest.raises(VacancyPageError):
        await _fetch(handler)

    assert len(requests) == 1


@pytest.mark.parametrize(
    ("error", "reason"),
    [(httpx2.ConnectError("weg"), "niet bereikbaar"), (httpx2.ReadTimeout("te laat"), "te traag")],
)
async def test_unreachable_site_gives_a_dutch_message(error: Exception, reason: str) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise error

    with pytest.raises(VacancyPageError) as caught:
        await _fetch(handler)

    assert (caught.value.status, caught.value.reason) == (502, reason)


async def test_page_without_text_is_refused() -> None:
    with pytest.raises(VacancyPageError) as caught:
        await _fetch(lambda request: httpx2.Response(200, text="<html><script>x()</script></html>"))

    assert (caught.value.status, caught.value.reason) == (422, "geen tekst")


# ---------- HTML naar tekst ----------


def test_html_without_end_tags_does_not_swallow_the_rest() -> None:
    html = (
        "<nav><ul><li>Home<li>Vacatures</ul></nav>"
        "<p>Eis een<p>Eis twee<div class='Cookie-banner'><div>x</div></div>Rest"
    )

    assert page_text(html) == "Eis een\nEis twee\nRest"
