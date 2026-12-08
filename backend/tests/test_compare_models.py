"""Het meetscript voor de modelkeuze (scripts/compare_models.py), met een nep-Ollama: er is geen echt model nodig."""

import httpx2
import pytest

from scripts.compare_models import load_vacancies, model_rows, to_markdown
from tests.helpers import OLLAMA_URL, TEST_MODEL, FakeOllama


@pytest.mark.anyio
async def test_each_vacancy_goes_to_the_model_and_ends_up_in_the_table() -> None:
    vacancies, expected = load_vacancies()
    answer = {
        "vacancyTitle": "Data engineer (32-40 uur)",
        "searchTerms": ["Data engineer", "Data developer"],
        "requirements": [{"label": "Python en SQL ken je door en door", "kind": "skill", "mustHave": True}],
        "educationLevel": "hbo",
    }
    ollama = FakeOllama(answer)

    rows, load_seconds = await model_rows(
        TEST_MODEL, OLLAMA_URL, 60, vacancies, expected, transport=httpx2.MockTransport(ollama)
    )

    # Eén keer laden, daarna één vraag per vacature.
    assert len(vacancies) == 6
    assert len(ollama.chat_bodies()) == 1 + len(vacancies)
    assert all(row.valid for row in rows)
    prose = next(row for row in rows if row.fixture == "data_engineer_proza.txt")
    assert (prose.title_ok, prose.level_ok, prose.search_terms) == (True, True, "Data engineer, Data developer")
    assert (prose.must_found, prose.must_total, prose.alternative_ok) == (1, 4, True)
    table = to_markdown(rows, {TEST_MODEL: load_seconds})
    assert f"| {TEST_MODEL} | 6/6 |" in table


@pytest.mark.anyio
async def test_answer_without_requirements_counts_as_not_usable() -> None:
    vacancies, expected = load_vacancies()
    ollama = FakeOllama(
        {"vacancyTitle": "x", "searchTerms": ["Data engineer"], "requirements": [], "educationLevel": None}
    )

    rows, _ = await model_rows(TEST_MODEL, OLLAMA_URL, 60, vacancies, expected, transport=httpx2.MockTransport(ollama))

    assert not any(row.valid for row in rows)
    assert rows[0].error == "Het taalmodel vond geen eisen in de vacature."
