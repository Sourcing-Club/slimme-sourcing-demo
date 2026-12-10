"""Client voor het taalmodel via Open WebUI: binnen een limiet, met een time-out en nette Nederlandse fouten.

Open WebUI draait op een eigen server (niet bij een externe AI-dienst) en heeft een API zoals die van OpenAI:
`POST /api/chat/completions` en `GET /api/models`, met een API-sleutel uit Open WebUI (Instellingen → Account).

Het antwoord moet JSON zijn volgens een schema dat we meesturen (`response_format`). Open WebUI geeft dat door aan
het model; de inhoud controleren we daarna zelf (app/ai/vacancy.py). In de log komen alleen het model, de duur en
aantallen: nooit de prompt, het antwoord of de sleutel.
"""

import json
import time
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

import httpx2

from app.core.config import Settings
from app.core.text import minutes_text
from app.services.http import send_with_retry
from app.services.rate_limit import ServiceLimiter

HEALTH_TIMEOUT_SECONDS = 3.0
HEALTH_TTL_SECONDS = 30.0

SWITCHED_OFF = "Het taalmodel staat uit (AI_ENABLED)."
NOT_CONFIGURED = "Het taalmodel is niet ingesteld (OPENWEBUI_URL, OPENWEBUI_API_KEY of OPENWEBUI_MODEL ontbreekt)."


class AiErrorKind(StrEnum):
    NOT_CONFIGURED = "not_configured"  # staat uit, of adres, sleutel of model ontbreekt
    AUTH_FAILED = "auth_failed"  # Open WebUI weigert de sleutel
    RATE_LIMITED = "rate_limited"  # te veel verzoeken, ook na opnieuw proberen
    UNREACHABLE = "unreachable"  # Open WebUI is niet bereikbaar
    TIMEOUT = "timeout"  # geen antwoord binnen AI_TIMEOUT_SECONDS
    MODEL_MISSING = "model_missing"  # het model staat niet in Open WebUI, of de sleutel mag het niet gebruiken
    BAD_RESPONSE = "bad_response"  # fout van Open WebUI, of geen geldig antwoord


class AiError(Exception):
    """Fout van het taalmodel. De melding is Nederlands, voor de beheerder, en bevat geen tekst uit de vacature of
    uit het antwoord van het model."""

    def __init__(self, kind: AiErrorKind, message: str) -> None:
        super().__init__(message)
        self.kind = kind
        self.message = message


@dataclass(frozen=True)
class ChatResult:
    data: dict[str, Any]
    model: str
    prompt_tokens: int | None
    output_tokens: int | None
    duration_ms: float


class OpenWebUIClient:
    """Eén exemplaar per proces (app.state.ai), gedeeld door alle gebruikers."""

    def __init__(
        self,
        settings: Settings,
        http: httpx2.AsyncClient,
        limiter: ServiceLimiter,
        *,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._settings = settings
        self._http = http
        self._limiter = limiter
        self._clock = clock
        # (geldig tot, reden of None): de status van het model, 30 seconden onthouden.
        self._health: tuple[float, str | None] | None = None

    @property
    def enabled(self) -> bool:
        return self._settings.ai_enabled

    @property
    def model(self) -> str:
        return self._settings.openwebui_model or ""

    @property
    def timeout_seconds(self) -> int:
        return self._settings.ai_timeout_seconds

    @property
    def _url(self) -> str:
        return (self._settings.openwebui_url or "").rstrip("/")

    def _headers(self) -> dict[str, str]:
        key = self._settings.openwebui_api_key
        return {"Authorization": f"Bearer {key.get_secret_value() if key else ''}"}

    def unavailable_reason(self) -> str | None:
        """None als het model gebruikt kan worden; anders waarom niet (staat uit, of is niet ingesteld)."""
        if not self.enabled:
            return SWITCHED_OFF
        if not self._url or not self.model or self._settings.openwebui_api_key is None:
            return NOT_CONFIGURED
        return None

    async def chat_json(self, *, system: str, user: str, schema: dict[str, Any], max_tokens: int) -> ChatResult:
        """Eén vraag aan het model. Het antwoord is JSON volgens `schema`. Gooit AiError als het niet lukt."""
        if reason := self.unavailable_reason():
            raise AiError(AiErrorKind.NOT_CONFIGURED, reason)
        body: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "stream": False,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "answer", "strict": True, "schema": strict_schema(schema)},
            },
            # Steeds hetzelfde antwoord op dezelfde vacature: het model moet eisen letterlijk kunnen overnemen.
            "temperature": 0,
            "max_tokens": max_tokens,
        }
        started = time.perf_counter()
        response = await self._post(body)
        if response.status_code == 400 and "response_format" in response.text:
            # Het model achter Open WebUI kent geen JSON-schema: dan vragen we gewoon JSON, met het schema erbij.
            body["response_format"] = {"type": "json_object"}
            body["messages"][0]["content"] = (
                f"{system}\n\nAnswer with JSON that follows this schema:\n{json.dumps(schema)}"
            )
            response = await self._post(body)
        if response.status_code >= 400:
            raise _error_for(response.status_code, self.model)
        payload: dict[str, Any] = {}
        try:
            payload = response.json()
            choice = payload["choices"][0]
            if choice.get("finish_reason") == "length":
                raise AiError(AiErrorKind.BAD_RESPONSE, "Het antwoord van het taalmodel was te lang en is afgebroken.")
            data = json.loads(choice["message"]["content"])
        except (ValueError, KeyError, IndexError, TypeError, AttributeError):
            data = None
        if not isinstance(data, dict):
            raise AiError(AiErrorKind.BAD_RESPONSE, "Het taalmodel gaf geen geldig antwoord.")
        usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else {}
        return ChatResult(
            data=data,
            model=self.model,
            prompt_tokens=_count(usage.get("prompt_tokens")),
            output_tokens=_count(usage.get("completion_tokens")),
            duration_ms=round((time.perf_counter() - started) * 1000, 1),
        )

    async def _post(self, body: dict[str, Any]) -> httpx2.Response:
        timeout = self.timeout_seconds
        request = self._http.build_request(
            "POST", f"{self._url}/api/chat/completions", json=body, headers=self._headers(), timeout=timeout
        )
        try:
            return await send_with_retry(self._http, self._limiter, request)
        except httpx2.TimeoutException:
            raise AiError(
                AiErrorKind.TIMEOUT, f"Het taalmodel gaf geen antwoord binnen {minutes_text(timeout)}."
            ) from None
        except httpx2.TransportError:
            raise AiError(AiErrorKind.UNREACHABLE, "Kan Open WebUI niet bereiken.") from None

    async def down_reason(self) -> str | None:
        """None als het model klaarstaat; anders een korte uitleg (voor `/api/v1/health`).

        Kost geen rekentijd: we vragen alleen de lijst met modellen op, hooguit elke 30 seconden.
        """
        if reason := self.unavailable_reason():
            return reason
        if self._health is not None and self._health[0] > self._clock():
            return self._health[1]
        reason = await self._check_model()
        self._health = (self._clock() + HEALTH_TTL_SECONDS, reason)
        return reason

    async def _check_model(self) -> str | None:
        try:
            response = await self._http.get(
                f"{self._url}/api/models", headers=self._headers(), timeout=HEALTH_TIMEOUT_SECONDS
            )
        except httpx2.TimeoutException:
            return "Open WebUI reageerde niet op tijd."
        except httpx2.TransportError:
            return "Kan Open WebUI niet bereiken."
        if response.status_code in (401, 403):
            return "Open WebUI weigert de sleutel (OPENWEBUI_API_KEY)."
        if response.status_code != 200:
            return f"Open WebUI gaf een fout (HTTP {response.status_code})."
        try:
            ids = {entry.get("id") for entry in response.json()["data"]}
        except (ValueError, KeyError, TypeError, AttributeError):
            return "Open WebUI gaf een onverwacht antwoord."
        if self.model not in ids:
            return f"Het model {self.model} staat niet in Open WebUI, of deze sleutel mag het niet gebruiken."
        return None


def strict_schema(schema: Any) -> Any:
    """Het JSON-schema in de strikte vorm: bij elk object `additionalProperties: false` en alle velden verplicht, en
    zonder `title`. Zo kan het model geen velden weglaten of erbij verzinnen."""
    if isinstance(schema, list):
        return [strict_schema(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    result: dict[str, Any] = {}
    for key, value in schema.items():
        if key == "title":
            continue
        if key in ("properties", "$defs") and isinstance(value, dict):
            # Hier zijn de sleutels namen van velden of definities, geen schema-woorden.
            result[key] = {name: strict_schema(item) for name, item in value.items()}
        else:
            result[key] = strict_schema(value)
    if result.get("type") == "object" and "properties" in result:
        result["additionalProperties"] = False
        result["required"] = list(result["properties"])
    return result


def _error_for(status: int, model: str) -> AiError:
    if status in (401, 403):
        return AiError(AiErrorKind.AUTH_FAILED, "Open WebUI weigert de sleutel. Controleer OPENWEBUI_API_KEY.")
    if status == 404:
        return AiError(
            AiErrorKind.MODEL_MISSING,
            f"Het model {model} staat niet in Open WebUI, of deze sleutel mag het niet gebruiken (OPENWEBUI_MODEL).",
        )
    if status == 429:
        return AiError(AiErrorKind.RATE_LIMITED, "Open WebUI meldt te veel verzoeken. Probeer het zo opnieuw.")
    return AiError(AiErrorKind.BAD_RESPONSE, f"Het taalmodel gaf een fout (HTTP {status}).")


def _count(value: object) -> int | None:
    return value if isinstance(value, int) else None
