"""De client voor het lokale taalmodel, tegen een nep-Ollama (geen echt model, geen netwerk)."""

import json

import httpx2
import pytest

from app.ai.ollama import NOT_CONFIGURED, SWITCHED_OFF, AiError, AiErrorKind
from tests.helpers import TEST_MODEL, FakeOllama, FakeTime, ai_settings, ollama_client

pytestmark = pytest.mark.anyio

SCHEMA = {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]}


async def _ask(handler, settings=None, time=None):
    async with ollama_client(handler, settings, time) as client:
        return await client.chat_json(system="opdracht", user="vraag", schema=SCHEMA, max_tokens=50)


async def _error(handler, settings=None) -> AiError:
    with pytest.raises(AiError) as caught:
        await _ask(handler, settings)
    return caught.value


async def test_question_goes_with_the_schema_and_the_answer_comes_back_as_json() -> None:
    ollama = FakeOllama({"ok": True})

    result = await _ask(ollama)

    assert (result.data, result.model, result.prompt_tokens, result.output_tokens) == (
        {"ok": True},
        TEST_MODEL,
        321,
        123,
    )
    [body] = ollama.chat_bodies()
    assert (body["model"], body["stream"], body["format"], body["think"]) == (TEST_MODEL, False, SCHEMA, False)
    assert [message["role"] for message in body["messages"]] == ["system", "user"]
    # Steeds hetzelfde antwoord op dezelfde vraag, en genoeg ruimte voor een hele vacature.
    assert (body["options"]["temperature"], body["options"]["num_predict"]) == (0, 50)
    assert body["options"]["num_ctx"] >= 8192


async def test_model_without_thinking_mode_is_asked_again_without_that_setting() -> None:
    answers = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        answers.append("think" in body)
        if "think" in body:
            return httpx2.Response(400, json={"error": f'"{TEST_MODEL}" does not support thinking'})
        return httpx2.Response(200, json={"message": {"content": '{"ok": true}'}, "done_reason": "stop"})

    result = await _ask(handler)

    assert result.data == {"ok": True}
    assert answers == [True, False]


async def test_busy_server_is_tried_again() -> None:
    statuses = [503, 200]

    def handler(request: httpx2.Request) -> httpx2.Response:
        status = statuses.pop(0)
        return httpx2.Response(status, json={"message": {"content": '{"ok": true}'}, "done_reason": "stop"})

    time = FakeTime()
    result = await _ask(handler, time=time)

    assert result.data == {"ok": True}
    assert time.sleeps == [2.0]


@pytest.mark.parametrize(
    ("ollama", "kind", "message"),
    [
        (FakeOllama(status=404), AiErrorKind.MODEL_MISSING, f"ollama pull {TEST_MODEL}"),
        (FakeOllama(status=500), AiErrorKind.BAD_RESPONSE, "HTTP 500"),
        (FakeOllama("dit is geen json"), AiErrorKind.BAD_RESPONSE, "geen geldig antwoord"),
        (FakeOllama(["een", "lijst"]), AiErrorKind.BAD_RESPONSE, "geen geldig antwoord"),
        (FakeOllama(error=httpx2.ConnectError("geweigerd")), AiErrorKind.UNREACHABLE, "Draait Ollama?"),
        (FakeOllama(error=httpx2.ReadTimeout("te laat")), AiErrorKind.TIMEOUT, "binnen 3 minuten"),
    ],
)
async def test_failures_become_dutch_messages(ollama: FakeOllama, kind: AiErrorKind, message: str) -> None:
    error = await _error(ollama)

    assert error.kind == kind
    assert message in error.message


async def test_answer_that_was_cut_off_is_refused() -> None:
    ollama = FakeOllama('{"ok": tr')
    ollama.done_reason = "length"

    error = await _error(ollama)

    assert (error.kind, error.message) == (
        AiErrorKind.BAD_RESPONSE,
        "Het antwoord van het taalmodel was te lang en is afgebroken.",
    )


@pytest.mark.parametrize(
    ("overrides", "reason"),
    [
        ({"ai_enabled": False}, SWITCHED_OFF),
        ({"ollama_model": None}, NOT_CONFIGURED),
        ({"ollama_url": None}, NOT_CONFIGURED),
    ],
)
async def test_model_that_is_off_or_not_configured_is_never_called(overrides: dict, reason: str) -> None:
    ollama = FakeOllama({"ok": True})
    settings = ai_settings(**overrides)

    error = await _error(ollama, settings)
    async with ollama_client(ollama, settings) as client:
        down_reason = await client.down_reason()

    assert (error.kind, error.message, down_reason) == (AiErrorKind.NOT_CONFIGURED, reason, reason)
    assert ollama.requests == []


async def test_model_is_up_when_ollama_has_it() -> None:
    ollama = FakeOllama()
    async with ollama_client(ollama) as client:
        assert await client.down_reason() is None

    # Alleen de lijst met modellen: de status kost geen rekentijd.
    assert [request.url.path for request in ollama.requests] == ["/api/tags"]


async def test_model_without_version_means_latest() -> None:
    ollama = FakeOllama()
    ollama.models = ["nep-model:latest"]
    async with ollama_client(ollama, ai_settings(ollama_model="nep-model")) as client:
        assert await client.down_reason() is None


@pytest.mark.parametrize(
    ("ollama", "reason"),
    [
        (FakeOllama(error=httpx2.ConnectError("geweigerd")), "Kan Ollama niet bereiken. Draait de container?"),
        (FakeOllama(error=httpx2.ReadTimeout("te laat")), "Ollama reageerde niet op tijd."),
    ],
)
async def test_model_is_down_when_ollama_does_not_answer(ollama: FakeOllama, reason: str) -> None:
    async with ollama_client(ollama) as client:
        assert await client.down_reason() == reason


async def test_model_is_down_when_it_is_not_downloaded_and_the_state_is_remembered() -> None:
    ollama, time = FakeOllama(), FakeTime()
    ollama.models = ["ander-model:1b"]
    async with ollama_client(ollama, time=time) as client:
        first = await client.down_reason()
        ollama.models = [TEST_MODEL]
        time.now += 29
        still = await client.down_reason()  # nog uit het geheugen
        time.now += 2
        later = await client.down_reason()

    assert first == f"Het model {TEST_MODEL} is nog niet gedownload (ollama pull {TEST_MODEL})."
    assert (still, later) == (first, None)
    assert len(ollama.requests) == 2
