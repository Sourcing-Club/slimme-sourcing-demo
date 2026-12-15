"""De client voor het taalmodel bij OpenAI, tegen een nep-OpenAI (geen echt model, geen netwerk, geen echte sleutel)."""

import json

import httpx2
import pytest

from app.ai.openai_client import NOT_CONFIGURED, SWITCHED_OFF, AiError, AiErrorKind, strict_schema
from tests.helpers import TEST_KEY, TEST_MODEL, FakeOpenAI, FakeTime, ai_client, ai_settings

pytestmark = pytest.mark.anyio

SCHEMA = {"type": "object", "title": "Antwoord", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]}


async def _ask(handler, settings=None, time=None):
    async with ai_client(handler, settings, time) as client:
        return await client.chat_json(system="opdracht", user="vraag", schema=SCHEMA, max_tokens=50)


async def _error(handler, settings=None) -> AiError:
    with pytest.raises(AiError) as caught:
        await _ask(handler, settings)
    return caught.value


async def test_question_goes_with_the_strict_schema_and_the_answer_comes_back_as_json() -> None:
    fake = FakeOpenAI({"ok": True})

    result = await _ask(fake)

    assert (result.data, result.model, result.prompt_tokens, result.output_tokens) == (
        {"ok": True},
        TEST_MODEL,
        321,
        123,
    )
    [request] = fake.requests
    assert (request.method, request.url.path) == ("POST", "/v1/chat/completions")
    assert request.headers["Authorization"] == f"Bearer {TEST_KEY}"
    [body] = fake.chat_bodies()
    assert body["model"] == TEST_MODEL
    assert body["messages"] == [{"role": "system", "content": "opdracht"}, {"role": "user", "content": "vraag"}]
    assert body["response_format"] == {
        "type": "json_schema",
        "json_schema": {
            "name": "answer",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {"ok": {"type": "boolean"}},
                "required": ["ok"],
                "additionalProperties": False,
            },
        },
    }
    assert (body["temperature"], body["max_completion_tokens"]) == (0, 50)


async def test_model_that_only_knows_the_default_temperature_gets_the_question_again_without() -> None:
    fake = FakeOpenAI({"ok": True})
    answers = iter([httpx2.Response(400, json={"error": {"message": "Unsupported value: 'temperature'"}})])

    async def handler(request: httpx2.Request) -> httpx2.Response:
        first = next(answers, None)
        if first is not None:
            fake.requests.append(request)
            return first
        return await fake(request)

    result = await _ask(handler)

    assert result.data == {"ok": True}
    first, second = fake.chat_bodies()
    assert "temperature" in first and "temperature" not in second


@pytest.mark.parametrize(
    ("fake", "kind", "message"),
    [
        (FakeOpenAI(status=401), AiErrorKind.AUTH_FAILED, "OpenAI weigert de sleutel. Controleer OPENAI_API_KEY."),
        (
            FakeOpenAI(status=404, error_code="model_not_found"),
            AiErrorKind.MODEL_MISSING,
            f"Het model {TEST_MODEL} bestaat niet bij OpenAI, of deze sleutel mag het niet gebruiken (OPENAI_MODEL).",
        ),
        (
            FakeOpenAI(status=429, error_code="insufficient_quota"),
            AiErrorKind.QUOTA_EXHAUSTED,
            "Het tegoed bij OpenAI is op.",
        ),
        (
            FakeOpenAI(status=429, error_code="rate_limit_exceeded"),
            AiErrorKind.RATE_LIMITED,
            "OpenAI meldt te veel verzoeken. Probeer het zo opnieuw.",
        ),
        (FakeOpenAI(status=500), AiErrorKind.BAD_RESPONSE, "Het taalmodel gaf een fout (HTTP 500)."),
        (FakeOpenAI("geen json"), AiErrorKind.BAD_RESPONSE, "Het taalmodel gaf geen geldig antwoord."),
        (FakeOpenAI("[1, 2]"), AiErrorKind.BAD_RESPONSE, "Het taalmodel gaf geen geldig antwoord."),
        (
            FakeOpenAI(error=httpx2.ConnectError("geweigerd")),
            AiErrorKind.UNREACHABLE,
            "Kan OpenAI niet bereiken.",
        ),
        (
            FakeOpenAI(error=httpx2.ReadTimeout("te laat")),
            AiErrorKind.TIMEOUT,
            "Het taalmodel gaf geen antwoord binnen 1 minuut.",
        ),
    ],
)
async def test_errors_become_a_dutch_message_without_text_from_openai(
    fake: FakeOpenAI, kind: AiErrorKind, message: str
) -> None:
    error = await _error(fake)

    assert (error.kind, error.message) == (kind, message)
    assert "nep-fout" not in error.message


async def test_too_long_or_refused_answer_is_not_used() -> None:
    cut_off = FakeOpenAI({"ok": True})
    cut_off.finish_reason = "length"
    refused = FakeOpenAI({"ok": True})
    refused.refusal = "Daar help ik niet mee."

    assert (await _error(cut_off)).message == "Het antwoord van het taalmodel was te lang en is afgebroken."
    assert (await _error(refused)).message == "Het taalmodel weigerde de vraag te beantwoorden."


@pytest.mark.parametrize(
    ("overrides", "reason"),
    [
        ({"ai_enabled": False}, SWITCHED_OFF),
        ({"openai_model": None}, NOT_CONFIGURED),
        ({"openai_api_key": None}, NOT_CONFIGURED),
    ],
)
async def test_switched_off_or_not_configured_asks_nothing(overrides: dict, reason: str) -> None:
    fake = FakeOpenAI({"ok": True})

    error = await _error(fake, ai_settings(**overrides))
    async with ai_client(fake, ai_settings(**overrides)) as client:
        down_reason = await client.down_reason()

    assert (error.kind, error.message, down_reason) == (AiErrorKind.NOT_CONFIGURED, reason, reason)
    assert fake.requests == []


async def test_model_is_up_when_openai_knows_it_and_asking_costs_no_credit() -> None:
    fake = FakeOpenAI()
    async with ai_client(fake) as client:
        assert await client.down_reason() is None

    [request] = fake.requests
    assert (request.method, request.url.path) == ("GET", f"/v1/models/{TEST_MODEL}")
    assert request.headers["Authorization"] == f"Bearer {TEST_KEY}"


@pytest.mark.parametrize(
    ("fake", "reason"),
    [
        (FakeOpenAI(error=httpx2.ConnectError("geweigerd")), "Kan OpenAI niet bereiken."),
        (FakeOpenAI(error=httpx2.ConnectTimeout("te laat")), "OpenAI reageerde niet op tijd."),
    ],
)
async def test_model_is_down_when_openai_cannot_be_reached(fake: FakeOpenAI, reason: str) -> None:
    async with ai_client(fake) as client:
        assert await client.down_reason() == reason


async def test_model_is_down_when_openai_refuses_the_key() -> None:
    async def wrong_key(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(401, json={"error": {"code": "invalid_api_key"}})

    async with ai_client(wrong_key) as client:
        assert await client.down_reason() == "OpenAI weigert de sleutel (OPENAI_API_KEY)."


async def test_unknown_model_is_down_and_the_state_is_remembered() -> None:
    fake, time = FakeOpenAI(), FakeTime()
    fake.models = ["ander-model"]
    async with ai_client(fake, time=time) as client:
        first = await client.down_reason()
        fake.models = [TEST_MODEL]
        time.now += 29
        still = await client.down_reason()  # nog uit het geheugen
        time.now += 2
        later = await client.down_reason()

    assert first == f"Het model {TEST_MODEL} bestaat niet bij OpenAI, of deze sleutel mag het niet gebruiken."
    assert (still, later) == (first, None)
    assert len(fake.requests) == 2


def test_strict_schema_closes_every_object_and_keeps_field_names() -> None:
    schema = {
        "title": "Profiel",
        "type": "object",
        "properties": {
            # Een veld dat 'title' heet, blijft gewoon staan.
            "title": {"type": "string", "title": "Title"},
            "level": {"anyOf": [{"enum": ["hbo", "wo"], "type": "string"}, {"type": "null"}]},
            "items": {"type": "array", "items": {"$ref": "#/$defs/Item"}},
        },
        "required": ["title"],
        "$defs": {"Item": {"title": "Item", "type": "object", "properties": {"label": {"type": "string"}}}},
    }

    strict = strict_schema(schema)

    assert json.dumps(strict, sort_keys=True) == json.dumps(
        {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "level": {"anyOf": [{"enum": ["hbo", "wo"], "type": "string"}, {"type": "null"}]},
                "items": {"type": "array", "items": {"$ref": "#/$defs/Item"}},
            },
            "required": ["title", "level", "items"],
            "$defs": {
                "Item": {
                    "type": "object",
                    "properties": {"label": {"type": "string"}},
                    "additionalProperties": False,
                    "required": ["label"],
                }
            },
            "additionalProperties": False,
        },
        sort_keys=True,
    )
