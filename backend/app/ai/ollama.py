"""Client voor Ollama: één aanroep tegelijk, een time-out, en nette Nederlandse fouten.

Het antwoord moet JSON zijn volgens een schema dat we meesturen (`format`); Ollama dwingt die vorm af. De inhoud
controleren we daarna zelf (app/ai/vacancy.py). In de log komen alleen het model, de duur en aantallen: nooit de
prompt of het antwoord.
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

# Ruim genoeg voor de opdracht, een hele vacaturepagina (max. 24.000 tekens) en het antwoord.
CONTEXT_TOKENS = 16384
# Zo lang blijft het model in het geheugen na een aanroep: een tweede vacature hoeft dan niet opnieuw te laden.
KEEP_ALIVE = "10m"
HEALTH_TIMEOUT_SECONDS = 3.0
HEALTH_TTL_SECONDS = 30.0

SWITCHED_OFF = "Het taalmodel staat uit (AI_ENABLED)."
NOT_CONFIGURED = "Het taalmodel is niet ingesteld (OLLAMA_URL of OLLAMA_MODEL ontbreekt)."


class AiErrorKind(StrEnum):
    NOT_CONFIGURED = "not_configured"  # staat uit, of adres of model ontbreekt
    UNREACHABLE = "unreachable"  # Ollama draait niet of is niet bereikbaar
    TIMEOUT = "timeout"  # geen antwoord binnen AI_TIMEOUT_SECONDS
    MODEL_MISSING = "model_missing"  # het model is niet gedownload
    BAD_RESPONSE = "bad_response"  # fout van Ollama, of geen geldig antwoord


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


class OllamaClient:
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
        return self._settings.ollama_model or ""

    @property
    def timeout_seconds(self) -> int:
        return self._settings.ai_timeout_seconds

    @property
    def _url(self) -> str:
        return (self._settings.ollama_url or "").rstrip("/")

    def unavailable_reason(self) -> str | None:
        """None als het model gebruikt kan worden; anders waarom niet (staat uit, of is niet ingesteld)."""
        if not self.enabled:
            return SWITCHED_OFF
        if not self._url or not self.model:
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
            "format": schema,
            # Geen 'hardop denken': dat kost op een laptop minuten en we willen alleen het antwoord.
            "think": False,
            # Steeds hetzelfde antwoord op dezelfde vacature, en geen straf op herhalen: het model moet eisen
            # letterlijk kunnen overnemen.
            "options": {
                "temperature": 0,
                "seed": 0,
                "presence_penalty": 0,
                "num_ctx": CONTEXT_TOKENS,
                "num_predict": max_tokens,
            },
            "keep_alive": KEEP_ALIVE,
        }
        started = time.perf_counter()
        response = await self._post(body)
        if response.status_code == 400 and "think" in response.text.lower():
            # Een model zonder denkstand kent deze instelling niet.
            del body["think"]
            response = await self._post(body)
        if response.status_code == 404:
            raise AiError(
                AiErrorKind.MODEL_MISSING,
                f"Het model {self.model} staat niet in Ollama. Download het met: ollama pull {self.model}",
            )
        if response.status_code >= 400:
            raise AiError(AiErrorKind.BAD_RESPONSE, f"Het taalmodel gaf een fout (HTTP {response.status_code}).")
        try:
            payload = response.json()
            if payload.get("done_reason") == "length":
                raise AiError(AiErrorKind.BAD_RESPONSE, "Het antwoord van het taalmodel was te lang en is afgebroken.")
            data = json.loads(payload["message"]["content"])
        except (ValueError, KeyError, TypeError, AttributeError):
            data = None
        if not isinstance(data, dict):
            raise AiError(AiErrorKind.BAD_RESPONSE, "Het taalmodel gaf geen geldig antwoord.")
        return ChatResult(
            data=data,
            model=self.model,
            prompt_tokens=_count(payload.get("prompt_eval_count")),
            output_tokens=_count(payload.get("eval_count")),
            duration_ms=round((time.perf_counter() - started) * 1000, 1),
        )

    async def _post(self, body: dict[str, Any]) -> httpx2.Response:
        timeout = self.timeout_seconds
        request = self._http.build_request("POST", f"{self._url}/api/chat", json=body, timeout=timeout)
        try:
            return await send_with_retry(self._http, self._limiter, request)
        except httpx2.TimeoutException:
            raise AiError(
                AiErrorKind.TIMEOUT, f"Het taalmodel gaf geen antwoord binnen {minutes_text(timeout)}."
            ) from None
        except httpx2.TransportError:
            raise AiError(AiErrorKind.UNREACHABLE, "Kan het taalmodel niet bereiken. Draait Ollama?") from None

    async def down_reason(self) -> str | None:
        """None als het model klaarstaat; anders een korte uitleg (voor `/api/v1/health`).

        Kost geen rekentijd: we vragen alleen de lijst met gedownloade modellen op, hooguit elke 30 seconden.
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
            response = await self._http.get(f"{self._url}/api/tags", timeout=HEALTH_TIMEOUT_SECONDS)
        except httpx2.TimeoutException:
            return "Ollama reageerde niet op tijd."
        except httpx2.TransportError:
            return "Kan Ollama niet bereiken. Draait de container?"
        if response.status_code != 200:
            return f"Ollama gaf een fout (HTTP {response.status_code})."
        try:
            names = {name for entry in response.json()["models"] for name in (entry.get("name"), entry.get("model"))}
        except (ValueError, KeyError, TypeError, AttributeError):
            return "Ollama gaf een onverwacht antwoord."
        # Zonder versie bedoelt Ollama ':latest'.
        wanted = self.model if ":" in self.model else f"{self.model}:latest"
        if wanted not in names:
            return f"Het model {self.model} is nog niet gedownload (ollama pull {self.model})."
        return None


def _count(value: object) -> int | None:
    return value if isinstance(value, int) else None
