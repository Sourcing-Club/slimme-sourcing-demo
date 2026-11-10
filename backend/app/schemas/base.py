"""Basis voor alle modellen die de API in- of uitgaan: JSON in camelCase (AGENTS.md §5)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

# Werkt een onderdeel of zoekmethode nu? Zoals `HealthState` in de frontend (scherm 8).
HealthState = Literal["up", "down"]


class ApiModel(BaseModel):
    """In Python snake_case, in JSON camelCase (bijv. `vacancy_title` en `vacancyTitle`)."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        validate_by_name=True,
        validate_by_alias=True,
        serialize_by_alias=True,
    )
