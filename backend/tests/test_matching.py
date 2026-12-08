"""Matching zonder database: wat de matcher te zien krijgt, en dat een fout van de matcher niets breekt."""

import dataclasses
import logging
import uuid

import pytest

from app.db import models
from app.schemas.vacancies import VacancyProfile
from app.services.candidates import _order
from app.services.error_log import ErrorLog
from app.services.matching import (
    CandidateForMatching,
    NullMatcher,
    RequirementMatch,
    candidate_explanation,
    match_group,
    match_score,
    requirement_explanation,
)
from app.services.searches import SearchJobs, SearchRuntime, _match
from tests.helpers import source_settings

# Verzonnen vacature en kandidaat.
VACANCY = VacancyProfile(vacancy_title="Dierenarts toezicht", search_terms=["Dierenarts"])
CANDIDATE = CandidateForMatching(
    candidate_id=uuid.uuid4(),
    job_title="Dierenarts",
    company="Praktijk Voorbeeld",
    profile_text="Dierenarts · Gent (verzonnen profiel)",
)


@pytest.mark.anyio
async def test_null_matcher_assesses_nobody() -> None:
    assert await NullMatcher().match(VACANCY, [CANDIDATE]) == []


def test_matcher_sees_no_name_place_of_residence_or_links() -> None:
    fields = {item.name for item in dataclasses.fields(CandidateForMatching)}

    assert fields == {"candidate_id", "job_title", "company", "profile_text", "details"}


class BrokenMatcher:
    async def match(self, vacancy, candidates):
        raise RuntimeError("Fout bij het profiel van Testpersoon Een")


def _database_gone():
    raise OSError("database weg")


@pytest.mark.anyio
async def test_failing_matcher_is_logged_without_its_text(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    runtime = SearchRuntime(
        settings=source_settings(),
        session_factory=_database_gone,
        context=None,
        cache=None,
        jobs=SearchJobs(),
        error_log=ErrorLog(_database_gone, retention_days=180),
        matcher=BrokenMatcher(),
    )

    # Geen uitzondering naar buiten: de zoekopdracht blijft bruikbaar, alleen zonder beoordeling.
    await _match(runtime, uuid.uuid4(), VACANCY, [CANDIDATE])

    [record] = [r for r in caplog.records if getattr(r, "fields", {}).get("event") == "match.failed"]
    assert record.fields["errorType"] == "RuntimeError"
    assert "Testpersoon" not in caplog.text


# ---------- groep, score en uitleg ----------


def _hard(status: str, confidence: float = 0.9) -> RequirementMatch:
    return RequirementMatch(label="Diploma diergeneeskunde", must_have=True, status=status, confidence=confidence)


def _nice(status: str) -> RequirementMatch:
    return RequirementMatch(label="Ervaring met toezicht", must_have=False, status=status, confidence=0.8)


@pytest.mark.parametrize(
    ("requirements", "group"),
    [
        ([], None),
        ([_hard("met"), _nice("not_met")], "proposed"),
        ([_hard("met"), _hard("unknown")], "little_info"),
        # Een harde eis die maar deels gehaald is: de recruiter moet het nakijken.
        ([_hard("partial")], "little_info"),
        # 'Niet gehaald' gaat voor 'onbekend'.
        ([_hard("unknown"), _hard("not_met")], "fails_requirement"),
        # Zonder harde eisen kan niemand er een missen.
        ([_nice("not_met")], "proposed"),
    ],
)
def test_group_follows_the_hard_requirements(requirements: list[RequirementMatch], group: str | None) -> None:
    assert match_group(requirements) == group


@pytest.mark.parametrize(
    ("requirements", "score"),
    [
        ([], None),
        ([_hard("met"), _hard("unknown"), _hard("not_met"), _nice("met")], 33),
        ([_hard("met"), _nice("not_met")], 100),
        # Deels gehaald telt half.
        ([_nice("met"), _nice("partial")], 75),
        ([_hard("partial")], 50),
        ([_hard("met"), _hard("partial"), _nice("partial")], 75),
        # Deels gehaald scoort hoger dan niet gehaald of onbekend.
        ([_hard("partial"), _hard("not_met")], 25),
        ([_hard("unknown"), _hard("not_met")], 0),
        # Precies een half rondt naar boven af (1 van 4 deels = 12,5).
        ([_hard("partial"), _hard("not_met"), _hard("not_met"), _hard("not_met")], 13),
    ],
)
def test_score_is_the_share_of_hard_requirements_met(requirements: list[RequirementMatch], score: int | None) -> None:
    assert match_score(requirements) == score


def test_explanations_say_what_was_found_and_how_sure() -> None:
    assert requirement_explanation(_hard("met", 0.824)) == "Volgens de beoordeling wel (82% zeker)."
    assert requirement_explanation(_hard("not_met", 0.95)) == "Volgens de beoordeling niet (95% zeker)."
    assert requirement_explanation(_hard("unknown", 0.6)) == "Niet te zeggen uit het profiel."
    assert candidate_explanation([_hard("met"), _hard("unknown"), _hard("not_met"), _nice("met")]) == (
        "1 van 3 harde eisen gehaald, 1 onbekend, 1 niet gehaald."
    )
    assert candidate_explanation([_nice("met"), _nice("unknown")]) == "Geen harde eisen. 1 van 2 pluspunten gehaald."
    assert candidate_explanation([]) is None


def _row(position: int, group: str | None = None, score: int | None = None, nice_met: int = 0) -> models.Candidate:
    requirements = [{"label": "Pré", "must_have": False, "status": "met", "confidence": 0.8}] * nice_met
    return models.Candidate(position=position, match_group=group, score=score, requirements=requirements)


def test_candidates_are_ordered_by_group_score_nice_to_haves_and_found_order() -> None:
    rows = [
        _row(0, "fails_requirement", 50),
        _row(1, "little_info", 50),
        _row(2, "proposed", 100),
        _row(3, "proposed", 100, nice_met=1),
        _row(4),  # zonder beoordeling: achteraan
        _row(5, "little_info", 0),
    ]

    assert [row.position for row in sorted(rows, key=_order)] == [3, 2, 1, 5, 0, 4]


def test_without_assessment_the_order_of_the_sources_stays() -> None:
    rows = [_row(2), _row(0), _row(1)]

    assert [row.position for row in sorted(rows, key=_order)] == [0, 1, 2]
