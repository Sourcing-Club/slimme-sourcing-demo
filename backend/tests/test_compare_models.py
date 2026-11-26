"""Het meetscript voor de modelkeuze (scripts/compare_models.py), met een nep-Ollama: er is geen echt model nodig."""

import httpx2
import pytest

from scripts.compare_models import load_vacancies, model_rows, rules_rows, to_markdown
from tests.helpers import OLLAMA_URL, TEST_MODEL, FakeOllama


def test_rules_alone_are_the_baseline() -> None:
    vacancies, expected = load_vacancies()

    rows = rules_rows(vacancies, expected)

    assert len(rows) == len(vacancies) == 6
    # In de vacature zonder kopjes vinden de regels geen functie en geen eisen: daar moet een model helpen.
    prose = next(row for row in rows if row.fixture == "data_engineer_proza.txt")
    assert (prose.title_ok, prose.must_found, prose.must_total) == (False, 0, 4)
    assert not any(row.injection_in_profile for row in rows)


@pytest.mark.anyio
async def test_each_vacancy_goes_to_the_model_and_ends_up_in_the_table() -> None:
    vacancies, expected = load_vacancies()
    answer = {
        "jobTitle": "Data engineer",
        "alternativeTitles": ["Data developer"],
        "requirements": [],
        "educationLevel": None,
        "keywords": [],
    }
    ollama = FakeOllama(answer)

    rows, load_seconds = await model_rows(
        TEST_MODEL, OLLAMA_URL, 60, vacancies, expected, transport=httpx2.MockTransport(ollama)
    )

    # Eén keer laden, daarna één vraag per vacature.
    assert len(ollama.chat_bodies()) == 1 + len(vacancies)
    assert all(row.valid for row in rows)
    prose = next(row for row in rows if row.fixture == "data_engineer_proza.txt")
    assert (prose.title_ok, prose.alternative_titles) == (True, "Data developer")
    table = to_markdown(rows, {TEST_MODEL: load_seconds})
    assert f"| {TEST_MODEL} | 6/6 |" in table
