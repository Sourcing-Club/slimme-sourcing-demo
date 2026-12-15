"""De client voor het taalmodel, tegen een nep-Open WebUI (geen echt model, geen netwerk)."""

import json
import logging

import httpx2
import pytest

from app.ai.openwebui import NOT_CONFIGURED, SWITCHED_OFF, AiError, AiErrorKind, strict_schema
from tests.helpers import (
    OPENWEBUI_API_KEY,
    TEST_MODEL,
    FakeOpenWebUI,
    FakeTime,
    ai_settings,
    openwebui_client,
)

pytestmark = pytest.mark.anyio

SCHEMA = {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]}


async def _ask(handler, settings=None, time=None):
    async with openwebui_client(handler, settings, time) as client:
        return await client.chat_json(system="opdracht", user="vraag", schema=SCHEMA, max_tokens=50)


async def _error(handler, settings=None) -> AiError:
    with pytest.raises(AiError) as caught:
        await _ask(handler, settings)
    return caught.value


def _completion(content: str = '{"ok": true}') -> dict:
    return {"choices": [{"message": {"content": content}, "finish_reason": "stop"}]}


async def test_question_goes_with_the_schema_and_the_answer_comes_back_as_json() -> None:
    server = FakeOpenWebUI({"ok": True})

    result = await _ask(server)

    assert (result.data, result.model, result.prompt_tokens, result.output_tokens) == (
        {"ok": True},
        TEST_MODEL,
        321,
        123,
    )
    [request] = server.requests
    assert str(request.url) == "https://openwebui.test/api/chat/completions"
    assert request.headers["Authorization"] == f"Bearer {OPENWEBUI_API_KEY}"
    [body] = server.chat_bodies()
    assert (body["model"], body["stream"], body["temperature"], body["max_tokens"]) == (TEST_MODEL, False, 0, 50)
    assert [message["role"] for message in body["messages"]] == ["system", "user"]
    assert body["response_format"] == {
        "type": "json_schema",
        "json_schema": {"name": "answer", "strict": True, "schema": strict_schema(SCHEMA)},
    }


def test_strict_schema_closes_every_object_and_drops_titles() -> None:
    schema = {
        "title": "Profiel",
        "type": "object",
        "properties": {
            "title": {"type": "string", "title": "Titel"},
            "items": {"type": "array", "items": {"$ref": "#/$defs/Item"}},
        },
        "required": ["items"],
        "$defs": {"Item": {"type": "object", "title": "Item", "properties": {"label": {"type": "string"}}}},
    }

    assert strict_schema(schema) == {
        "type": "object",
        # Een veld dat 'title' heet blijft gewoon staan.
        "properties": {"title": {"type": "string"}, "items": {"type": "array", "items": {"$ref": "#/$defs/Item"}}},
        "required": ["title", "items"],
        "additionalProperties": False,
        "$defs": {
            "Item": {
                "type": "object",
                "properties": {"label": {"type": "string"}},
                "additionalProperties": False,
                "required": ["label"],
            }
        },
    }


async def test_model_without_json_schema_support_is_asked_for_plain_json() -> None:
    formats = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        formats.append(body["response_format"]["type"])
        if body["response_format"]["type"] == "json_schema":
            return httpx2.Response(400, json={"detail": "response_format json_schema is not supported"})
        assert json.dumps(SCHEMA) in body["messages"][0]["content"]
        return httpx2.Response(200, json=_completion())

    result = await _ask(handler)

    assert result.data == {"ok": True}
    assert formats == ["json_schema", "json_object"]


async def test_answer_without_usage_still_works() -> None:
    result = await _ask(lambda request: httpx2.Response(200, json=_completion()))

    assert (result.data, result.prompt_tokens, result.output_tokens) == ({"ok": True}, None, None)


async def test_busy_server_is_tried_again() -> None:
    statuses = [503, 200]

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(statuses.pop(0), json=_completion())

    time = FakeTime()
    result = await _ask(handler, time=time)

    assert result.data == {"ok": True}
    assert time.sleeps == [2.0]


@pytest.mark.parametrize(
    ("server", "kind", "message"),
    [
        (FakeOpenWebUI(status=404), AiErrorKind.MODEL_MISSING, f"Het model {TEST_MODEL} staat niet in Open WebUI"),
        (FakeOpenWebUI(status=429), AiErrorKind.RATE_LIMITED, "te veel verzoeken"),
        (FakeOpenWebUI(status=500), AiErrorKind.BAD_RESPONSE, "HTTP 500"),
        (FakeOpenWebUI("dit is geen json"), AiErrorKind.BAD_RESPONSE, "geen geldig antwoord"),
        (FakeOpenWebUI(["een", "lijst"]), AiErrorKind.BAD_RESPONSE, "geen geldig antwoord"),
        (FakeOpenWebUI(error=httpx2.ConnectError("geweigerd")), AiErrorKind.UNREACHABLE, "Kan Open WebUI niet"),
        (FakeOpenWebUI(error=httpx2.ReadTimeout("te laat")), AiErrorKind.TIMEOUT, "binnen 3 minuten"),
    ],
)
async def test_failures_become_dutch_messages(server: FakeOpenWebUI, kind: AiErrorKind, message: str) -> None:
    error = await _error(server)

    assert error.kind == kind
    assert message in error.message


async def test_wrong_key_is_refused_and_never_shown(caplog: pytest.LogCaptureFixture) -> None:
    server = FakeOpenWebUI({"ok": True})
    settings = ai_settings(openwebui_api_key="verkeerde-sleutel")

    with caplog.at_level(logging.DEBUG):
        error = await _error(server, settings)

    assert (error.kind, error.message) == (
        AiErrorKind.AUTH_FAILED,
        "Open WebUI weigert de sleutel. Controleer OPENWEBUI_API_KEY.",
    )
    assert "verkeerde-sleutel" not in caplog.text
    assert "verkeerde-sleutel" not in repr(settings)


async def test_answer_that_was_cut_off_is_refused() -> None:
    server = FakeOpenWebUI('{"ok": tr')
    server.finish_reason = "length"

    error = await _error(server)

    assert (error.kind, error.message) == (
        AiErrorKind.BAD_RESPONSE,
        "Het antwoord van het taalmodel was te lang en is afgebroken.",
    )


@pytest.mark.parametrize(
    ("overrides", "reason"),
    [
        ({"ai_enabled": False}, SWITCHED_OFF),
        ({"openwebui_model": None}, NOT_CONFIGURED),
        ({"openwebui_url": None}, NOT_CONFIGURED),
        ({"openwebui_api_key": None}, NOT_CONFIGURED),
    ],
)
async def test_model_that_is_off_or_not_configured_is_never_called(overrides: dict, reason: str) -> None:
    server = FakeOpenWebUI({"ok": True})
    settings = ai_settings(**overrides)

    error = await _error(server, settings)
    async with openwebui_client(server, settings) as client:
        down_reason = await client.down_reason()

    assert (error.kind, error.message, down_reason) == (AiErrorKind.NOT_CONFIGURED, reason, reason)
    assert server.requests == []


async def test_model_is_up_when_open_webui_has_it() -> None:
    server = FakeOpenWebUI()
    async with openwebui_client(server) as client:
        assert await client.down_reason() is None

    # Alleen de lijst met modellen: de status kost geen rekentijd.
    assert [request.url.path for request in server.requests] == ["/api/models"]


@pytest.mark.parametrize(
    ("server", "settings", "reason"),
    [
        (
            FakeOpenWebUI(error=httpx2.ConnectError("geweigerd")),
            ai_settings(),
            "Kan Open WebUI niet bereiken.",
        ),
        (FakeOpenWebUI(error=httpx2.ReadTimeout("te laat")), ai_settings(), "Open WebUI reageerde niet op tijd."),
        (
            FakeOpenWebUI(),
            ai_settings(openwebui_api_key="verkeerd"),
            "Open WebUI weigert de sleutel (OPENWEBUI_API_KEY).",
        ),
    ],
)
async def test_model_is_down_when_open_webui_does_not_answer(server, settings, reason: str) -> None:
    async with openwebui_client(server, settings) as client:
        assert await client.down_reason() == reason


async def test_model_is_down_when_it_is_not_in_open_webui_and_the_state_is_remembered() -> None:
    server, time = FakeOpenWebUI(), FakeTime()
    server.models = ["ander-model:1b"]
    async with openwebui_client(server, time=time) as client:
        first = await client.down_reason()
        server.models = [TEST_MODEL]
        time.now += 29
        still = await client.down_reason()  # nog uit het geheugen
        time.now += 2
        later = await client.down_reason()

    assert first == f"Het model {TEST_MODEL} staat niet in Open WebUI, of deze sleutel mag het niet gebruiken."
    assert (still, later) == (first, None)
    assert len(server.requests) == 2
