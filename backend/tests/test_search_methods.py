"""GET /api/v1/search-methods: welke bronnen er zijn, of ze werken en welke opties ze hebben."""

import logging

import httpx2
import pytest
from fastapi.testclient import TestClient

from app.api.deps import current_user
from app.main import create_app
from tests.helpers import fake_user


def _searxng_up(request: httpx2.Request) -> httpx2.Response:
    """Nep-SearXNG die op /healthz antwoordt. Er gaat niets naar internet."""
    return httpx2.Response(200 if request.url.path == "/healthz" else 404, text="OK")


def _get_methods(make_settings, handler=_searxng_up, **overrides) -> list[dict]:
    app = create_app(make_settings(**overrides), transport=httpx2.MockTransport(handler))
    app.dependency_overrides[current_user] = lambda: fake_user("recruiter")
    with TestClient(app) as client:
        response = client.get("/api/v1/search-methods")
    assert response.status_code == 200
    return response.json()


def test_search_methods_need_login(client: TestClient) -> None:
    assert client.get("/api/v1/search-methods").status_code == 401


def test_linkedin_xray_without_search_engine_is_listed_as_unavailable(make_settings) -> None:
    [method] = _get_methods(make_settings)

    assert method["id"] == "linkedin-xray"
    assert method["name"] == "LinkedIn (via zoekmachine)"
    assert method["available"] is False
    assert (
        method["unavailableReason"] == "Er is geen zoekmachine ingesteld (SEARXNG_URL ontbreekt). Vraag de beheerder."
    )


def test_linkedin_xray_with_searxng_is_available(make_settings) -> None:
    [method] = _get_methods(make_settings, searxng_url="http://searxng.test:8080")

    assert method["available"] is True
    assert method["unavailableReason"] is None


def test_state_is_up_when_searxng_answers(make_settings) -> None:
    [method] = _get_methods(make_settings, searxng_url="http://searxng.test:8080")

    assert (method["state"], method["stateReason"]) == ("up", None)


def test_state_is_down_with_a_reason_when_searxng_is_unreachable(make_settings) -> None:
    def unreachable(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("verbinding geweigerd", request=request)

    [method] = _get_methods(make_settings, handler=unreachable, searxng_url="http://searxng.test:8080")

    # Ingesteld (dus te kiezen), maar werkt nu niet.
    assert (method["available"], method["state"]) == (True, "down")
    assert method["stateReason"] == "Kan SearXNG niet bereiken. Draait de container?"


def test_state_is_down_when_not_configured(make_settings) -> None:
    [method] = _get_methods(make_settings)

    assert (method["state"], method["stateReason"]) == ("down", method["unavailableReason"])


def test_options_of_the_script_are_described_for_the_form(make_settings) -> None:
    [method] = _get_methods(make_settings)
    options = {option["key"]: option for option in method["options"]}

    assert list(options) == [
        "jobTitles",
        "keywords",
        "exclude",
        "companies",
        "certifications",
        "education",
        "country",
        "maxResults",
        "provider",
    ]
    assert options["jobTitles"]["type"] == "text-list"
    assert options["jobTitles"]["label"] == "Functietitel"
    assert options["education"]["choices"][2] == {"value": "master", "label": "Master"}
    assert options["country"]["default"] == "nl"
    assert {"value": "be", "label": "België"} in options["country"]["choices"]
    assert (options["maxResults"]["type"], options["maxResults"]["minimum"], options["maxResults"]["maximum"]) == (
        "number",
        1,
        200,
    )
    assert options["provider"]["choices"][0] == {"value": "auto", "label": "Automatisch"}


def test_disabled_sources_are_not_listed(make_settings) -> None:
    assert _get_methods(make_settings, enabled_sources=[]) == []


def test_unknown_source_in_settings_gives_a_warning(make_settings, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING)

    methods = _get_methods(make_settings, enabled_sources=["linkedin-xray", "linkedn"])

    assert [method["id"] for method in methods] == ["linkedin-xray"]
    assert "Onbekende bron in ENABLED_SOURCES" in caplog.messages


def test_exa_is_only_listed_when_enabled_and_needs_a_key(make_settings) -> None:
    assert [method["id"] for method in _get_methods(make_settings)] == ["linkedin-xray"]

    methods = _get_methods(make_settings, enabled_sources=["linkedin-xray", "exa"])
    exa = next(method for method in methods if method["id"] == "exa")

    assert exa["available"] is False
    assert exa["unavailableReason"] == "Er is geen sleutel voor Exa ingesteld (EXA_KEY ontbreekt). Vraag de beheerder."
    options = {option["key"]: option for option in exa["options"]}
    assert (options["query"]["type"], options["query"]["required"]) == ("text", True)
    assert (options["linkedinOnly"]["type"], options["linkedinOnly"]["default"]) == ("boolean", False)
    assert options["searchType"]["choices"][0] == {"value": "lite", "label": "Snel en goedkoop"}
    assert options["notAt"]["type"] == "text-list"
    assert options["maxResults"]["maximum"] == 100


def test_exa_with_key_is_available(make_settings) -> None:
    methods = _get_methods(make_settings, enabled_sources=["exa"], exa_key="nep-sleutel-voor-tests")

    assert [(method["id"], method["available"], method["state"]) for method in methods] == [("exa", True, "up")]
