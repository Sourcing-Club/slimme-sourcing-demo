"""Status van de backend.

- GET /health: open en kort, voor Docker en monitoring. 503 als iets niet werkt (featurekaart scherm 1).
- GET /api/v1/health: per onderdeel, voor scherm 8. Alleen de beheerder; altijd 200, de storing staat in `state`
  (docs/backend-contract.md endpoint 7). Het AI-model staat erbij als het taalmodel aan staat (AI_ENABLED).
"""

from typing import Literal

from fastapi import APIRouter, Request, Response

from app import __version__
from app.ai.openwebui import OpenWebUIClient
from app.api.routing import api_router
from app.db.session import check_database
from app.schemas.base import ApiModel, HealthState

router = APIRouter(tags=["beheer"])
v1_router = api_router("/health", tag="beheer", access="admin")

CheckStatus = Literal["ok", "down"]


class Liveness(ApiModel):
    """Bewust zonder details (geen foutteksten, adressen of aantallen): dit endpoint is open."""

    status: CheckStatus
    version: str
    checks: dict[str, CheckStatus]


class HealthCheck(ApiModel):
    id: str
    # Naam voor de beheerder. Zo kan er een onderdeel bij komen zonder de frontend aan te passen.
    name: str
    state: HealthState


class Health(ApiModel):
    checks: list[HealthCheck]


@router.get(
    "/health",
    response_model=Liveness,
    summary="Draait de backend? (open, voor Docker)",
    responses={503: {"model": Liveness, "description": "Een onderdeel werkt niet"}},
)
async def liveness(request: Request, response: Response) -> Liveness:
    checks: dict[str, CheckStatus] = {
        "database": "ok" if await check_database(request.app.state.db_engine) else "down",
    }
    status: CheckStatus = "ok" if all(value == "ok" for value in checks.values()) else "down"
    if status != "ok":
        response.status_code = 503
    return Liveness(status=status, version=__version__, checks=checks)


@v1_router.get("", response_model=Health, summary="Status per onderdeel (beheerder)")
async def system_health(request: Request) -> Health:
    database_up = await check_database(request.app.state.db_engine)
    checks = [
        HealthCheck(id="api", name="Backend / API", state="up"),
        HealthCheck(id="database", name="Database", state="up" if database_up else "down"),
    ]
    ai: OpenWebUIClient = request.app.state.ai
    if ai.enabled:
        # Werkt de sleutel en staat het model in Open WebUI? Hooguit 30 seconden oud (app/ai/openwebui.py).
        model_up = await ai.down_reason() is None
        checks.append(HealthCheck(id="ai-model", name="AI-model (Open WebUI)", state="up" if model_up else "down"))
    return Health(checks=checks)
