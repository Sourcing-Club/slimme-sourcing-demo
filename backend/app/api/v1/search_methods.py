"""Zoekmethoden (#158, #167): welke bronnen er zijn, of ze werken en welke opties ze hebben."""

from fastapi import Request

from app.api.routing import api_router
from app.schemas.search_methods import SearchMethod, describe_options
from app.sources import enabled_sources

router = api_router("/search-methods", tag="zoekmethoden")


@router.get("", response_model=list[SearchMethod], summary="Zoekmethoden en hun opties")
async def list_search_methods(request: Request) -> list[SearchMethod]:
    """De bronnen die aan staan (ENABLED_SOURCES), met hun opties voor scherm 3.

    Een bron die aan staat maar niet is ingesteld (bijv. de sleutel ontbreekt), staat erin met `available: false`.
    Inloggen (401 zonder sessie) komt in stap 4 van docs/plannen/issam-zoekbackend.md.
    """
    settings = request.app.state.settings
    methods: list[SearchMethod] = []
    for source in enabled_sources(settings):
        reason = source.unavailable_reason(settings)
        methods.append(
            SearchMethod(
                id=source.id,
                name=source.name,
                description=source.description,
                available=reason is None,
                unavailable_reason=reason,
                options=describe_options(source.options_model),
            )
        )
    return methods
