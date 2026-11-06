"""GET /health: draait de backend en kan hij bij de database? Open, zonder sessie (featurekaart scherm 1)."""

from typing import Literal

from fastapi import APIRouter, Request, Response

from app import __version__
from app.db.session import check_database
from app.schemas.base import ApiModel

router = APIRouter(tags=["beheer"])

CheckStatus = Literal["ok", "down"]


class Health(ApiModel):
    """Bewust zonder details (geen foutteksten, adressen of aantallen): dit endpoint is open."""

    status: CheckStatus
    version: str
    checks: dict[str, CheckStatus]


@router.get(
    "/health",
    response_model=Health,
    summary="Status van de backend",
    responses={503: {"model": Health, "description": "Een onderdeel werkt niet"}},
)
async def health(request: Request, response: Response) -> Health:
    checks: dict[str, CheckStatus] = {
        "database": "ok" if await check_database(request.app.state.db_engine) else "down",
    }
    status: CheckStatus = "ok" if all(value == "ok" for value in checks.values()) else "down"
    if status != "ok":
        response.status_code = 503
    return Health(status=status, version=__version__, checks=checks)
