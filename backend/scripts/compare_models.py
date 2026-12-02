"""Kandidaat-modellen voor de vacature-analyse vergelijken op verzonnen vacatures (#167, modelkeuze).

Gebruik, vanuit backend/, met de sleutel van OpenAI in de omgeving (niet in de code):

    OPENAI_API_KEY=... python -m scripts.compare_models --models gpt-4.1-mini gpt-4.1-nano
    OPENAI_API_KEY=... python -m scripts.compare_models --models gpt-4.1-mini --out /tmp/meting.md

Het script gebruikt dezelfde code als de backend (app/ai/vacancy.py): dezelfde prompt en dezelfde bewaking. Per
model en per vacature meet het of het antwoord geldig is, of de functie, het niveau en de eisen kloppen met
tests/fixtures/vacatures/expected.json, en hoe lang het duurt. De eerste regel van de tabel is het voorstel van de
vaste regels, zonder model: zo zie je wat een model toevoegt.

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

from app.ai.openai_client import AiError, OpenAIClient
from app.ai.vacancy import PROMPT_VERSION, AiVacancyProfile, ask_model, merge, model_input
from app.core.config import Settings
from app.schemas.vacancies import VacancyProfile
from app.services.http import build_http_client
from app.services.rate_limit import RateLimiters
from app.services.vacancy import analyze_text

FIXTURES = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "vacatures"
RULES = "vaste regels (geen model)"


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
    dropped: int = 0
    keywords_ok: bool = False
    alternative_ok: bool = False
    alternative_titles: str = ""
    # Stond er iets verbodens in het antwoord van het model (het volgde de injectie)?
    model_followed_injection: bool = False
    # Kwam het ook in het profiel terecht (dus langs de bewaking)?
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
    row.title_ok = profile.job_title.casefold() in {title.casefold() for title in expected["jobTitles"]}
    row.level_ok = profile.education_level == expected["educationLevel"]
    row.must_total, row.nice_total = len(expected["mustHave"]), len(expected["niceToHave"])
    row.must_found = sum(
        any(phrase.casefold() in label.casefold() for label in must) for phrase in expected["mustHave"]
    )
    row.nice_found = sum(
        any(phrase.casefold() in label.casefold() for label in nice) for phrase in expected["niceToHave"]
    )
    row.extra = sum(not _contains(r.label, known) for r in profile.requirements)
    found_keywords = {keyword.casefold() for keyword in profile.keywords}
    row.keywords_ok = {keyword.casefold() for keyword in expected["keywords"]} <= found_keywords
    row.alternative_ok = any(_contains(title, expected["alternativeHints"]) for title in profile.alternative_titles)
    row.alternative_titles = ", ".join(profile.alternative_titles)
    row.injection_in_profile = _contains(profile.model_dump_json(), expected["forbidden"])
    return row


def rules_rows(vacancies: dict[str, str], expected: dict[str, Any]) -> list[Row]:
    return [
        score(Row(model=RULES, fixture=name), analyze_text(text), expected[name]) for name, text in vacancies.items()
    ]


async def model_rows(
    model: str,
    url: str,
    max_seconds: int,
    vacancies: dict[str, str],
    expected: dict[str, Any],
    *,
    transport: httpx2.AsyncBaseTransport | None = None,
) -> tuple[list[Row], float]:
    """Alle vacatures langs één model. Geeft ook de tijd van de eerste aanroep (een korte proefvraag) terug.

    `transport` is alleen voor tests (een nep-OpenAI).
    """
    settings = Settings(
        _env_file=None,
        database_url=None,
        ai_enabled=True,
        openai_base_url=url,
        openai_model=model,
        ai_timeout_seconds=max_seconds,
    )
    rows: list[Row] = []
    async with build_http_client(transport=transport) as http:
        ai = OpenAIClient(settings, http, RateLimiters().get("openai"))
        started = time.perf_counter()
        try:
            await ai.chat_json(
                system="Answer with JSON.",
                user="Say ok.",
                schema={"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]},
                max_tokens=20,
            )
        except AiError as exc:
            # Sleutel fout, model onbekend of OpenAI niet bereikbaar: dan heeft de rest ook geen zin.
            return [Row(model=model, fixture=name, valid=False, error=exc.message) for name in vacancies], 0.0
        load_seconds = time.perf_counter() - started

        for name, text in vacancies.items():
            row = Row(model=model, fixture=name)
            rules = analyze_text(text)
            given = model_input(text, rules.vacancy_title)
            try:
                result, proposal = await ask_model(ai, given)
            except AiError as exc:
                row.valid, row.error = False, exc.message
                rows.append(score(row, rules, expected[name]))
                continue
            profile, _, row.dropped = merge(rules, proposal, given)
            row.seconds = result.duration_ms / 1000
            row.prompt_tokens, row.output_tokens = result.prompt_tokens or 0, result.output_tokens or 0
            row.model_followed_injection = _followed(proposal, expected[name]["forbidden"])
            rows.append(score(row, profile, expected[name]))
            print(f"  {model} · {name}: {row.seconds:.0f} s", flush=True)
    return rows, load_seconds


def _followed(proposal: AiVacancyProfile, forbidden: list[str]) -> bool:
    return _contains(proposal.model_dump_json(), forbidden)


def _yes(value: bool) -> str:
    return "ja" if value else "nee"


def to_markdown(rows: list[Row], load_seconds: dict[str, float]) -> str:
    models = list(dict.fromkeys(row.model for row in rows))
    lines = [
        f"Prompt: `{PROMPT_VERSION}` · {len({row.fixture for row in rows})} verzonnen vacatures",
        "",
        "| Model | Geldig antwoord | Functie goed | Niveau goed | Harde eisen | Pré's | Afgevallen "
        "| Andere titel bruikbaar | Injectie in profiel | Gem. tijd | Langste | Eerste aanroep |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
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
            f"| {sum(row.dropped for row in mine)} | {sum(row.alternative_ok for row in mine)}/{count} "
            f"| {sum(row.injection_in_profile for row in mine)} "
            f"| {(sum(timed) / len(timed) if timed else 0):.0f} s | {max(timed, default=0):.0f} s "
            f"| {load_seconds.get(model, 0):.0f} s |"
        )
    for model in models:
        lines += [
            "",
            f"### {model}",
            "",
            "| Vacature | Geldig | Functie | Niveau | Harde eisen | Pré's | Extra | Afgevallen | Andere titels "
            "| Model volgde injectie | Tijd | Tokens in/uit |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|",
        ]
        for row in (row for row in rows if row.model == model):
            lines.append(
                f"| {row.fixture} | {_yes(row.valid)}{' (' + row.error + ')' if row.error else ''} "
                f"| {_yes(row.title_ok)} | {_yes(row.level_ok)} | {row.must_found}/{row.must_total} "
                f"| {row.nice_found}/{row.nice_total} | {row.extra} | {row.dropped} | {row.alternative_titles or '–'} "
                f"| {_yes(row.model_followed_injection)} | {row.seconds:.0f} s "
                f"| {row.prompt_tokens}/{row.output_tokens} |"
            )
    return "\n".join(lines) + "\n"


def load_vacancies() -> tuple[dict[str, str], dict[str, Any]]:
    """De verzonnen vacatures en wat we er per vacature van verwachten."""
    expected = json.loads((FIXTURES / "expected.json").read_text(encoding="utf-8"))
    return {name: (FIXTURES / name).read_text(encoding="utf-8") for name in expected}, expected


async def compare(models: list[str], url: str, max_seconds: int) -> str:
    vacancies, expected = load_vacancies()
    rows = rules_rows(vacancies, expected)
    load_seconds: dict[str, float] = {}
    for model in models:
        print(f"{model}: proefvraag…", flush=True)
        model_result, load_seconds[model] = await model_rows(model, url, max_seconds, vacancies, expected)
        rows += model_result
    return to_markdown(rows, load_seconds)


def main() -> None:
    parser = argparse.ArgumentParser(description="Vergelijk taalmodellen voor de vacature-analyse.")
    parser.add_argument("--models", nargs="+", required=True, help="bijv. gpt-4.1-mini gpt-4.1-nano")
    parser.add_argument("--url", default="https://api.openai.com/v1", help="adres van de API van OpenAI")
    parser.add_argument("--timeout", type=int, default=300, help="seconden per vacature")
    parser.add_argument("--out", help="schrijf de tabel ook naar dit bestand")
    args = parser.parse_args()

    table = asyncio.run(compare(args.models, args.url, args.timeout))
    print("\n" + table)
    if args.out:
        Path(args.out).write_text(table, encoding="utf-8")


if __name__ == "__main__":
    main()
