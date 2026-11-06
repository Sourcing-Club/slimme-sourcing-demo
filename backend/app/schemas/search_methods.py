"""Zoekmethoden (bronnen) voor scherm 3: welke er zijn en welke opties ze hebben."""

from typing import Any, Literal

from app.schemas.base import ApiModel
from app.sources.base import SourceOptions


class OptionChoice(ApiModel):
    value: str
    label: str


class SearchMethodOption(ApiModel):
    """Eén instelling van een bron. De frontend maakt er zelf een formulierveld van."""

    # Naam van de optie in de JSON van een zoekopdracht (camelCase).
    key: str
    label: str
    # text-list = lijst met termen, choice = keuzelijst, number = getal.
    type: Literal["text-list", "choice", "number"]
    help: str | None = None
    default: Any = None
    choices: list[OptionChoice] | None = None
    minimum: int | None = None
    maximum: int | None = None


class SearchMethod(ApiModel):
    """Dezelfde velden als `SearchMethod` in de frontend (id, name, description), plus beschikbaarheid en opties."""

    id: str
    name: str
    description: str | None = None
    available: bool
    # Waarom de bron nu niet kan zoeken, bijv. 'sleutel ontbreekt'.
    unavailable_reason: str | None = None
    options: list[SearchMethodOption]


def describe_options(model: type[SourceOptions]) -> list[SearchMethodOption]:
    """Zet het optiemodel van een bron om naar formuliervelden, met de Nederlandse titels uit het model."""
    options: list[SearchMethodOption] = []
    for key, prop in model.model_json_schema(by_alias=True).get("properties", {}).items():
        choices = None
        if "enum" in prop:
            option_type = "choice"
            labels = prop.get("choiceLabels", {})
            choices = [OptionChoice(value=value, label=labels.get(value, value)) for value in prop["enum"]]
        elif prop.get("type") == "array":
            option_type = "text-list"
        elif prop.get("type") == "integer":
            option_type = "number"
        else:
            continue  # (nog) geen formulierveld voor dit soort optie
        options.append(
            SearchMethodOption(
                key=key,
                label=prop.get("title", key),
                type=option_type,
                help=prop.get("description"),
                default=prop.get("default"),
                choices=choices,
                minimum=prop.get("minimum"),
                maximum=prop.get("maximum"),
            )
        )
    return options
