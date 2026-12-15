"""Alle bronnen van de backend. Welke aan staan, bepaalt ENABLED_SOURCES (app/core/config.py)."""

from app.core.config import Settings
from app.sources.base import Source
from app.sources.exa import ExaSource
from app.sources.linkedin_xray import LinkedInXraySource
from app.sources.orcid import OrcidSource

# Een nieuwe bron: één bestand in deze map, en hier toevoegen (zie app/sources/base.py).
ALL_SOURCES: tuple[Source, ...] = (LinkedInXraySource(), ExaSource(), OrcidSource())


def enabled_sources(settings: Settings) -> list[Source]:
    return [source for source in ALL_SOURCES if source.id in settings.enabled_sources]


def unknown_source_ids(settings: Settings) -> list[str]:
    """Namen in ENABLED_SOURCES die geen bron zijn, bijv. door een typefout."""
    known = {source.id for source in ALL_SOURCES}
    return [source_id for source_id in settings.enabled_sources if source_id not in known]
