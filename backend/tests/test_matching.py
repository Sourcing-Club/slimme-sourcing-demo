"""Matching zonder database: wat de matcher te zien krijgt, en dat een fout van de matcher niets breekt."""

import dataclasses
import logging
import uuid

import pytest

from app.schemas.vacancies import VacancyProfile
from app.services.error_log import ErrorLog
from app.services.matching import CandidateForMatching, NullMatcher
from app.services.searches import SearchJobs, SearchRuntime, _match
from tests.helpers import source_settings

# Verzonnen vacature en kandidaat.
VACANCY = VacancyProfile(vacancy_title="Dierenarts toezicht", job_title="Dierenarts")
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
