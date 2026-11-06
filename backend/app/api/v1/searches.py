"""Zoekopdrachten (#164)."""

from app.api.routing import api_router
from app.schemas.searches import SearchSummary

router = api_router("/searches", tag="zoekopdrachten")


@router.get("", response_model=list[SearchSummary], summary="Eigen zoekopdrachten")
async def list_searches() -> list[SearchSummary]:
    """De zoekopdrachten van de ingelogde gebruiker, voor het overzicht (scherm 2).

    Skelet (03-opzet-genereren, A3): nog een lege lijst. Inloggen (401 zonder sessie) komt in stap 4 en de echte
    zoekopdrachten in stap 5 van docs/plannen/issam-zoekbackend.md.
    """
    return []
