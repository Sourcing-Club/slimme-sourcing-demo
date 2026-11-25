"""Fouten als application/problem+json (RFC 9457), altijd met correlationId (AGENTS.md §5).

De `title` is voor de gebruiker: Nederlands (B1), zonder technische details. De frontend toont hem letterlijk.
Zet nooit persoonsgegevens, stacktraces of SQL in `title` of `detail`.
Onverwachte fouten (500) vangt de middleware af (core/middleware.py).
"""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import correlation_id_var
from app.schemas.base import ApiModel

PROBLEM_MEDIA_TYPE = "application/problem+json"

# Dezelfde teksten als in de frontend (frontend/api/client.ts), zodat de gebruiker overal hetzelfde leest.
DEFAULT_TITLES: dict[int, str] = {
    400: "De gegevens kloppen niet",
    401: "Je bent niet (meer) ingelogd",
    403: "Je hebt geen toegang tot deze gegevens",
    404: "Niet gevonden",
    405: "Deze actie kan hier niet",
    409: "Dit is al door iemand anders aangepast",
    413: "Het bestand is te groot",
    415: "Dit soort bestand kan de server niet lezen",
    422: "De gegevens kloppen niet",
    429: "Te veel verzoeken. Probeer het over een paar minuten opnieuw",
    500: "Er ging iets mis op de server",
    503: "De dienst is tijdelijk niet beschikbaar",
}

# Waarom een veld niet klopt, in gewone taal. Sleutel = het fouttype van Pydantic.
_REASONS: dict[str, str] = {
    "missing": "verplicht",
    "string_too_short": "te kort",
    "string_too_long": "te lang",
    "too_short": "te weinig waarden",
    "too_long": "te veel waarden",
    "string_type": "moet tekst zijn",
    "int_parsing": "moet een geheel getal zijn",
    "int_type": "moet een geheel getal zijn",
    "float_parsing": "moet een getal zijn",
    "bool_parsing": "moet ja of nee zijn",
    "greater_than": "te klein",
    "greater_than_equal": "te klein",
    "less_than": "te groot",
    "less_than_equal": "te groot",
    "literal_error": "geen geldige keuze",
    "enum": "geen geldige keuze",
    "uuid_parsing": "geen geldig id",
    "url_parsing": "geen geldige link",
    "url_scheme": "geen geldige link",
    "json_invalid": "geen geldige JSON",
    "extra_forbidden": "onbekend veld",
}


class InvalidParam(ApiModel):
    name: str
    reason: str


class ProblemDetails(ApiModel):
    """Fout volgens RFC 9457. Dezelfde vorm als `ProblemDetails` in de frontend."""

    type: str = "about:blank"
    title: str
    status: int
    detail: str | None = None
    correlation_id: str | None = None
    invalid_params: list[InvalidParam] | None = None


# Voor de OpenAPI-spec: elk endpoint onder /api/v1 kan een problem+json-fout geven.
PROBLEM_RESPONSES: dict[int | str, dict[str, Any]] = {
    "default": {
        "model": ProblemDetails,
        "description": "Fout als application/problem+json, met correlationId",
        "content": {PROBLEM_MEDIA_TYPE: {"schema": {"$ref": "#/components/schemas/ProblemDetails"}}},
    }
}


class AppError(Exception):
    """Verwachte fout met een nette melding voor de gebruiker, bijv. 'bron niet bereikbaar'."""

    def __init__(
        self,
        status: int,
        title: str | None = None,
        detail: str | None = None,
        type_: str = "about:blank",
        headers: dict[str, str] | None = None,
        invalid_params: list["InvalidParam"] | None = None,
    ):
        self.status = status
        self.title = title or default_title(status)
        self.detail = detail
        self.type = type_
        # Bijv. Retry-After bij 429.
        self.headers = headers
        # Welk veld niet klopt, zoals bij een 422 van de invoercontrole.
        self.invalid_params = invalid_params
        super().__init__(self.title)


def default_title(status: int) -> str:
    if status in DEFAULT_TITLES:
        return DEFAULT_TITLES[status]
    return DEFAULT_TITLES[500] if status >= 500 else "Er ging iets mis"


def problem_response(
    status: int,
    *,
    title: str | None = None,
    detail: str | None = None,
    type_: str = "about:blank",
    invalid_params: list[InvalidParam] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    problem = ProblemDetails(
        type=type_,
        title=title or default_title(status),
        status=status,
        detail=detail,
        correlation_id=correlation_id_var.get(),
        invalid_params=invalid_params,
    )
    return JSONResponse(
        problem.model_dump(mode="json", exclude_none=True),
        status_code=status,
        media_type=PROBLEM_MEDIA_TYPE,
        headers=headers,
    )


async def _handle_app_error(_: Request, exc: AppError) -> JSONResponse:
    return problem_response(
        exc.status,
        title=exc.title,
        detail=exc.detail,
        type_=exc.type,
        headers=exc.headers,
        invalid_params=exc.invalid_params,
    )


async def _handle_http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    # Alleen de Nederlandse standaardtitel: de tekst van Starlette ('Not Found') is Engels en technisch.
    # Headers (zoals Allow bij 405) blijven wel staan.
    return problem_response(exc.status_code, headers=exc.headers)


async def _handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    # Per veld de naam en de reden, maar nooit de ingevulde waarde (die kan persoonsgegevens bevatten).
    invalid = [_invalid_param(error) for error in exc.errors()]
    names = ", ".join(dict.fromkeys(param.name for param in invalid))
    return problem_response(422, detail=f"Controleer: {names}.", invalid_params=invalid)


def reason_for(error_type: str) -> str:
    """Waarom een veld niet klopt, in gewone taal (voor `invalidParams`)."""
    return _REASONS.get(error_type, "ongeldige waarde")


def _invalid_param(error: dict[str, Any]) -> InvalidParam:
    loc, error_type = error["loc"], error["type"]
    # ('body', 'maxResults') -> 'maxResults'. Het eerste deel zegt alleen waar het veld stond (body, query, path).
    name = "verzoek" if error_type == "json_invalid" or len(loc) <= 1 else ".".join(str(part) for part in loc[1:])
    return InvalidParam(name=name, reason=reason_for(error_type))


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _handle_app_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
