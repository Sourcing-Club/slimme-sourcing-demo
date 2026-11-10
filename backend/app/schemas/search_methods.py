"""Zoekmethoden (bronnen) voor scherm 3: welke er zijn en welke opties ze hebben."""

from typing import Any, Literal

from app.schemas.base import ApiModel, HealthState
from app.sources.base import SourceOptions


class OptionChoice(ApiModel):
    value: str
    label: str


class SearchMethodOption(ApiModel):
    """Eén instelling van een bron. De frontend maakt er zelf een formulierveld van."""

    # Naam van de optie in de JSON van een zoekopdracht (camelCase).
    key: str
    label: str
    # text = tekstveld, text-list = lijst met termen, choice = keuzelijst, number = getal, boolean = vinkje.
    type: Literal["text", "text-list", "choice", "number", "boolean"]
    required: bool = False
    help: str | None = None
    default: Any = None
    choices: list[OptionChoice] | None = None
    minimum: int | None = None
    maximum: int | None = None


class SearchMethod(ApiModel):
    """Dezelfde velden als `SearchMethod` in de frontend (id, name, description, state), plus instellingen en opties."""

    id: str
    name: str
    description: str | None = None
    # Werkt de bron nu? 'down' als hij niet is ingesteld, dicht is na een blokkade of niet antwoordt (30 s cache).
    state: HealthState
    # Waarom 'down', bijv. 'Kan SearXNG niet bereiken'. Voor scherm 8.
    state_reason: str | None = None
    # Is de bron ingesteld? Alleen dan kan hij in POST /searches.
    available: bool
    # Waarom de bron niet is ingesteld, bijv. 'sleutel ontbreekt'.
    unavailable_reason: str | None = None
    options: list[SearchMethodOption]


def describe_options(model: type[SourceOptions]) -> list[SearchMethodOption]:
    """Zet het optiemodel van een bron om naar formuliervelden, met de Nederlandse titels uit het model."""
    schema = model.model_json_schema(by_alias=True)
    required = set(schema.get("required", []))
    simple_types = {"string": "text", "array": "text-list", "integer": "number", "boolean": "boolean"}
    options: list[SearchMethodOption] = []
    for key, prop in schema.get("properties", {}).items():
        choices = None
        if "enum" in prop:
            option_type = "choice"
            labels = prop.get("choiceLabels", {})
            choices = [OptionChoice(value=value, label=labels.get(value, value)) for value in prop["enum"]]
        elif prop.get("type") in simple_types:
            option_type = simple_types[prop["type"]]
        else:
            continue  # (nog) geen formulierveld voor dit soort optie
        options.append(
            SearchMethodOption(
                key=key,
                label=prop.get("title", key),
                type=option_type,
                required=key in required,
                help=prop.get("description"),
                default=prop.get("default"),
                choices=choices,
                minimum=prop.get("minimum"),
                maximum=prop.get("maximum"),
            )
        )
    return options
