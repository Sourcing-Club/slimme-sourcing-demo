"""Zoekmethoden (#158, #167): welke bronnen er zijn, of ze werken en welke opties ze hebben."""

from fastapi import Request

from app.api.routing import api_router
from app.schemas.search_methods import SearchMethod, describe_options
from app.services.searches import SearchRuntime
from app.services.source_health import SourceHealth
from app.sources import enabled_sources

router = api_router("/search-methods", tag="zoekmethoden")


@router.get("", response_model=list[SearchMethod], summary="Zoekmethoden, hun status en hun opties")
async def list_search_methods(request: Request) -> list[SearchMethod]:
    """De bronnen die aan staan (ENABLED_SOURCES), met hun opties voor scherm 3 en hun status voor scherm 8.

    - `available`: de bron is ingesteld (bijv. de sleutel staat in .env). Alleen dan kan hij in een zoekopdracht.
    - `state`: de bron werkt nu. `down` als hij niet is ingesteld, na een blokkade even dicht is, of (de eigen
      SearXNG) niet antwoordt. De status is hooguit 30 seconden oud. Betaalde diensten vragen we niets.
    """
    settings = request.app.state.settings
    runtime: SearchRuntime = request.app.state.search_runtime
    health: SourceHealth = request.app.state.source_health
    sources = enabled_sources(settings)
    down_reasons = await health.down_reasons(sources, runtime.context)
    methods: list[SearchMethod] = []
    for source, down_reason in zip(sources, down_reasons, strict=True):
        reason = source.unavailable_reason(settings)
        methods.append(
            SearchMethod(
                id=source.id,
                name=source.name,
                description=source.description,
                state="up" if down_reason is None else "down",
                state_reason=down_reason,
                available=reason is None,
                unavailable_reason=reason,
                options=describe_options(source.options_model),
            )
        )
    return methods
