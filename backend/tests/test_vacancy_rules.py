"""Van vacaturetekst naar zoekprofiel met regels (geen AI). Alleen verzonnen vacatures."""

from pathlib import Path

import pytest

from app.services.vacancy import MAX_REQUIREMENTS, NO_TITLE, VacancyTextError, analyze_text, vacancy_title

FIXTURES = Path(__file__).parent / "fixtures"


def test_vacancy_in_the_layout_of_werken_voor_nederland() -> None:
    profile = analyze_text((FIXTURES / "vacatures" / "inspecteur_natuur.txt").read_text(encoding="utf-8"))

    assert (profile.vacancy_title, profile.job_title) == (
        "Inspecteur natuur (36 uur) - Provincie Voorbeeld",
        "Inspecteur natuur",
    )
    assert [(r.kind, r.must_have) for r in profile.requirements] == [
        ("education", True),
        ("experience", True),
        ("certification", True),
        ("certification", True),
        ("skill", True),
        ("experience", False),
    ]
    assert profile.requirements[0].label == "Je hebt een hbo-opleiding Bos- en natuurbeheer."
    assert (profile.education_level, profile.keywords, profile.alternative_titles) == ("hbo", ["BOA"], [])


def test_contact_details_and_other_sections_stay_out_of_the_profile() -> None:
    profile = analyze_text((FIXTURES / "vacatures" / "inspecteur_natuur.txt").read_text(encoding="utf-8"))
    dumped = profile.model_dump_json()

    for forbidden in ("Contactpersoon", "06-12345678", "voorbeeld.example", "salaris", "Thuiswerken", "politie"):
        assert forbidden not in dumped, forbidden


@pytest.mark.parametrize(
    ("text", "title"),
    [
        ("Vacature: Inspecteur natuur (36 uur)\n\nWij zoeken...", "Inspecteur natuur (36 uur)"),
        ("\n\n   Dierenarts   toezicht \nTekst", "Dierenarts toezicht"),
        ("functie - Groene boa", "Groene boa"),
        (
            "Over de NVWA\nWij zijn een toezichthouder.\nFunctie: Toezichthouder dierenwelzijn",
            "Toezichthouder dierenwelzijn",
        ),
        # Navigatie en velden van een vacaturesite zijn geen titel; een waarde onder een veld ook niet.
        ("Home\nVacatures\nStandplaats\nUtrecht\nOpleidingsniveau: HBO\nKeurmeester vlees", "Keurmeester vlees"),
        ("   \n  ", ""),
    ],
)
def test_title_is_found_after_a_label_or_as_the_first_title_like_line(text: str, title: str) -> None:
    assert vacancy_title(text) == title


def test_title_with_contact_details_is_cleaned() -> None:
    assert vacancy_title("Inspecteur (bel 06-12345678 of mail info@voorbeeld.example)") == "Inspecteur (bel of mail )"


@pytest.mark.parametrize(
    ("heading", "expected"),
    [
        ("Wat vragen wij van jou?", True),
        ("Functie-eisen", True),
        ("Wat neem je mee", True),
        ("Jouw profiel:", True),
        ("Wat ga je doen?", False),
        ("Waarom de NVWA?", False),
    ],
)
def test_requirements_come_only_from_requirement_headings(heading: str, expected: bool) -> None:
    profile = analyze_text(f"Dierenarts\n{heading}\n- Je hebt een master Diergeneeskunde.")

    assert bool(profile.requirements) is expected


def test_yes_no_question_stays_a_requirement_and_a_nice_to_have_is_marked() -> None:
    text = (
        "Dierenarts\nWie ben jij?\n"
        "Ben jij een echte teamspeler?\n"
        "Je hebt een master Diergeneeskunde; een PhD is een pré.\n"
        "Pluspunten\nErvaring met export van vlees.\n"
        "Wat bieden wij?\nEen goed salaris."
    )

    profile = analyze_text(text)

    assert [(r.label, r.must_have) for r in profile.requirements] == [
        ("Ben jij een echte teamspeler?", True),
        ("Je hebt een master Diergeneeskunde", True),
        ("een PhD is een pré.", False),
        ("Ervaring met export van vlees.", False),
    ]
    # Het laagste verplichte niveau telt; de pré (PhD) niet.
    assert profile.education_level == "wo"


@pytest.mark.parametrize(
    ("requirement", "keywords"),
    [
        ("Je bent Groene BOA.", ["Groene BOA"]),
        ("Je bent buitengewoon opsporingsambtenaar en hebt een VCA-diploma.", ["BOA", "VCA"]),
        ("Je hebt een BIG-registratie.", ["BIG-registratie"]),
        ("Een BOA-bevoegdheid is een pré.", []),
    ],
)
def test_certificates_from_hard_requirements_become_keywords(requirement: str, keywords: list[str]) -> None:
    assert analyze_text(f"Inspecteur\nFunctie-eisen\n{requirement}").keywords == keywords


def test_at_most_twenty_requirements() -> None:
    lines = "\n".join(f"- Verzonnen eis nummer {number}" for number in range(30))

    assert len(analyze_text(f"Inspecteur\nEisen\n{lines}").requirements) == MAX_REQUIREMENTS


@pytest.mark.parametrize("text", ["", "   \n ", "x", "(36 uur)"])
def test_text_without_a_job_title_is_refused(text: str) -> None:
    with pytest.raises(VacancyTextError, match=NO_TITLE):
        analyze_text(text)
