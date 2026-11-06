"""Basis voor alle modellen die de API in- of uitgaan: JSON in camelCase (AGENTS.md §5)."""

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class ApiModel(BaseModel):
    """In Python snake_case, in JSON camelCase (bijv. `vacancy_title` en `vacancyTitle`)."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        validate_by_name=True,
        validate_by_alias=True,
        serialize_by_alias=True,
    )
