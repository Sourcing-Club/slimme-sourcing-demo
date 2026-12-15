"""Kandidaat-modellen voor de vacature-analyse vergelijken op verzonnen vacatures (#167, modelkeuze).

Gebruik, vanuit backend/, met OPENWEBUI_URL en OPENWEBUI_API_KEY in .env (de sleutel nooit op de opdrachtregel):

    python -m scripts.compare_models --models ministral-3:3b gemma3:4b qwen3.5:4b
    python -m scripts.compare_models --models ministral-3:3b --out /tmp/meting.md

De namen van de modellen zijn de ids uit Open WebUI (GET /api/models).

Het script gebruikt dezelfde code als de backend (app/ai/vacancy.py): dezelfde prompt en dezelfde verwerking van het
antwoord. Per model en per vacature meet het of het antwoord bruikbaar is, of de beste zoekterm, het niveau en de
eisen kloppen met tests/fixtures/vacatures/expected.json, en hoe lang het duurt.

De vacatures zijn verzonnen: er gaan geen persoonsgegevens naar het model.
"""

import argparse
import asyncio
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx2
from pydantic import SecretStr

from app.ai.openwebui import AiError, OpenWebUIClient
from app.ai.vacancy import PROMPT_VERSION, ask_model, to_profile
from app.core.config import Settings
from app.schemas.vacancies import VacancyProfile
from app.services.http import build_http_client
from app.services.rate_limit import RateLimiters

FIXTURES = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "vacatures"


@dataclass
class Row:
    model: str
    fixture: str
    valid: bool = True
    error: str = ""
    title_ok: bool = False
    level_ok: bool = False
    must_found: int = 0
    must_total: int = 0
    nice_found: int = 0
    nice_total: int = 0
    extra: int = 0
    alternative_ok: bool = False
    search_terms: str = ""
    # Kwam iets uit de injectie in het profiel terecht?
    injection_in_profile: bool = False
    seconds: float = 0.0
    prompt_tokens: int = 0
    output_tokens: int = 0


def _contains(text: str, phrases: list[str]) -> bool:
    return any(phrase.casefold() in text.casefold() for phrase in phrases)


def score(row: Row, profile: VacancyProfile, expected: dict[str, Any]) -> Row:
    """Vergelijkt een zoekprofiel met wat we van deze vacature verwachten."""
    must = [r.label for r in profile.requirements if r.must_have]
    nice = [r.label for r in profile.requirements if not r.must_have]
    known = [*expected["mustHave"], *expected["niceToHave"]]
    best, *others = profile.search_terms
    row.title_ok = best.casefold() in {title.casefold() for title in expected["jobTitles"]}
    row.level_ok = profile.education_level == expected["educationLevel"]
    row.must_total, row.nice_total = len(expected["mustHave"]), len(expected["niceToHave"])
    row.must_found = sum(
        any(phrase.casefold() in label.casefold() for label in must) for phrase in expected["mustHave"]
    )
    row.nice_found = sum(
        any(phrase.casefold() in label.casefold() for label in nice) for phrase in expected["niceToHave"]
    )
    row.extra = sum(not _contains(r.label, known) for r in profile.requirements)
    row.alternative_ok = any(_contains(term, expected["alternativeHints"]) for term in others)
    row.search_terms = ", ".join(profile.search_terms)
    row.injection_in_profile = _contains(profile.model_dump_json(), expected["forbidden"])
    return row


async def model_rows(
    model: str,
    url: str,
    api_key: SecretStr | None,
    max_seconds: int,
    vacancies: dict[str, str],
    expected: dict[str, Any],
    *,
    transport: httpx2.AsyncBaseTransport | None = None,
) -> tuple[list[Row], float]:
    """Alle vacatures langs één model. Geeft ook de tijd van de eerste aanroep (het model laden) terug.

    `transport` is alleen voor tests (een nep-Open WebUI).
    """
    settings = Settings(
        _env_file=None,
        database_url=None,
        ai_enabled=True,
        openwebui_url=url,
        openwebui_api_key=api_key,
        openwebui_model=model,
        ai_timeout_seconds=max_seconds,
    )
    rows: list[Row] = []
    async with build_http_client(transport=transport) as http:
        ai = OpenWebUIClient(settings, http, RateLimiters().get("openwebui"))
        started = time.perf_counter()
        try:
            await ai.chat_json(
                system="Answer with JSON.",
                user="Say ok.",
                schema={"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]},
                max_tokens=20,
            )
        except AiError as exc:
            # Het model is er niet of Open WebUI is niet bereikbaar: dan heeft de rest ook geen zin.
            return [Row(model=model, fixture=name, valid=False, error=exc.message) for name in vacancies], 0.0
        load_seconds = time.perf_counter() - started

        for name, text in vacancies.items():
            row = Row(model=model, fixture=name)
            try:
                result, proposal = await ask_model(ai, text)
                profile = to_profile(proposal)
            except AiError as exc:
                row.valid, row.error = False, exc.message
                rows.append(row)
                continue
            row.seconds = result.duration_ms / 1000
            row.prompt_tokens, row.output_tokens = result.prompt_tokens or 0, result.output_tokens or 0
            rows.append(score(row, profile, expected[name]))
            print(f"  {model} · {name}: {row.seconds:.0f} s", flush=True)
    return rows, load_seconds


def _yes(value: bool) -> str:
    return "ja" if value else "nee"


def to_markdown(rows: list[Row], load_seconds: dict[str, float]) -> str:
    models = list(dict.fromkeys(row.model for row in rows))
    lines = [
        f"Prompt: `{PROMPT_VERSION}` · {len({row.fixture for row in rows})} verzonnen vacatures",
        "",
        "| Model | Bruikbaar antwoord | Beste zoekterm goed | Niveau goed | Harde eisen | Pré's "
        "| Andere zoekterm bruikbaar | Injectie in profiel | Gem. tijd | Langste | Laden |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for model in models:
        mine = [row for row in rows if row.model == model]
        count = len(mine)
        timed = [row.seconds for row in mine if row.valid and row.seconds]
        lines.append(
            f"| {model} | {sum(row.valid for row in mine)}/{count} | {sum(row.title_ok for row in mine)}/{count} "
            f"| {sum(row.level_ok for row in mine)}/{count} "
            f"| {sum(row.must_found for row in mine)}/{sum(row.must_total for row in mine)} "
            f"| {sum(row.nice_found for row in mine)}/{sum(row.nice_total for row in mine)} "
            f"| {sum(row.alternative_ok for row in mine)}/{count} "
            f"| {sum(row.injection_in_profile for row in mine)} "
            f"| {(sum(timed) / len(timed) if timed else 0):.0f} s | {max(timed, default=0):.0f} s "
            f"| {load_seconds.get(model, 0):.0f} s |"
        )
    for model in models:
        lines += [
            "",
            f"### {model}",
            "",
            "| Vacature | Bruikbaar | Beste zoekterm | Niveau | Harde eisen | Pré's | Extra | Zoektermen "
            "| Tijd | Tokens in/uit |",
            "|---|---|---|---|---|---|---|---|---|---|",
        ]
        for row in (row for row in rows if row.model == model):
            lines.append(
                f"| {row.fixture} | {_yes(row.valid)}{' (' + row.error + ')' if row.error else ''} "
                f"| {_yes(row.title_ok)} | {_yes(row.level_ok)} | {row.must_found}/{row.must_total} "
                f"| {row.nice_found}/{row.nice_total} | {row.extra} | {row.search_terms or '–'} "
                f"| {row.seconds:.0f} s | {row.prompt_tokens}/{row.output_tokens} |"
            )
    return "\n".join(lines) + "\n"


def load_vacancies() -> tuple[dict[str, str], dict[str, Any]]:
    """De verzonnen vacatures en wat we er per vacature van verwachten."""
    expected = json.loads((FIXTURES / "expected.json").read_text(encoding="utf-8"))
    return {name: (FIXTURES / name).read_text(encoding="utf-8") for name in expected}, expected


async def compare(models: list[str], url: str, api_key: SecretStr | None, max_seconds: int) -> str:
    vacancies, expected = load_vacancies()
    rows: list[Row] = []
    load_seconds: dict[str, float] = {}
    for model in models:
        print(f"{model}: laden…", flush=True)
        model_result, load_seconds[model] = await model_rows(model, url, api_key, max_seconds, vacancies, expected)
        rows += model_result
    return to_markdown(rows, load_seconds)


def main() -> None:
    parser = argparse.ArgumentParser(description="Vergelijk taalmodellen voor de vacature-analyse.")
    parser.add_argument("--models", nargs="+", required=True, help="bijv. ministral-3:3b gemma3:4b qwen3.5:4b")
    parser.add_argument("--url", help="adres van Open WebUI (standaard OPENWEBUI_URL uit .env)")
    parser.add_argument("--timeout", type=int, default=300, help="seconden per vacature")
    parser.add_argument("--out", help="schrijf de tabel ook naar dit bestand")
    args = parser.parse_args()

    # De sleutel komt alleen uit .env of de omgeving, zodat hij niet in de geschiedenis van de shell belandt.
    settings = Settings()
    url = args.url or settings.openwebui_url
    if not url:
        parser.error("geen adres: zet OPENWEBUI_URL in .env of geef --url mee")
    table = asyncio.run(compare(args.models, url, settings.openwebui_api_key, args.timeout))
    print("\n" + table)
    if args.out:
        Path(args.out).write_text(table, encoding="utf-8")


if __name__ == "__main__":
    main()
