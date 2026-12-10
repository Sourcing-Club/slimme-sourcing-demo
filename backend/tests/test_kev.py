"""De Kev-matcher, tegen een nep-Kev (geen echt model, geen netwerk). Alleen verzonnen gegevens."""

import json
import uuid
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from app.ai.kev import MAX_STATE_CHARS, KevMatcher, build_state
from app.ai.openwebui import AiError, AiErrorKind
from app.core.config import Settings
from app.main import build_matcher
from app.schemas.vacancies import VacancyProfile, VacancyRequirement
from app.services.matching import CandidateForMatching, NullMatcher
from app.services.rate_limit import RateLimiters
from tests.helpers import FakeTime, fixture_json

pytestmark = pytest.mark.anyio

KEV_URL = "http://kev.test:8009"

VACANCY = VacancyProfile(
    vacancy_title="Dierenarts toezicht",
    search_terms=["Dierenarts"],
    requirements=[
        VacancyRequirement(label="Diploma diergeneeskunde", kind="education"),
        VacancyRequirement(label="Ervaring met slachthuistoezicht", kind="experience", must_have=False),
    ],
)


def _candidate(**overrides: Any) -> CandidateForMatching:
    values: dict[str, Any] = {
        "candidate_id": uuid.uuid4(),
        "job_title": "Dierenarts",
        "company": "Praktijk Voorbeeld",
        "profile_text": "Dierenarts sinds 2015 (verzonnen profiel).",
        "details": {"Opleiding": "Diergeneeskunde (fictief)"},
    }
    values.update(overrides)
    return CandidateForMatching(**values)


def _settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {"database_url": None, "kev_url": KEV_URL, "kev_api_key": "geheim-test"}
    values.update(overrides)
    return Settings(_env_file=None, **values)


class FakeKev:
    """Nep-Kev: bewaart de verzoeken en geeft steeds hetzelfde antwoord (of een fout)."""

    def __init__(self, answer: dict[str, Any] | None = None, status: int = 200) -> None:
        self.answer = answer if answer is not None else fixture_json("kev_systemone.json")
        self.status = status
        self.requests: list[httpx2.Request] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        return httpx2.Response(self.status, json=self.answer)

    def bodies(self) -> list[dict[str, Any]]:
        return [json.loads(request.content) for request in self.requests]


async def _match(
    handler: Callable[[httpx2.Request], httpx2.Response],
    candidates: list[CandidateForMatching],
    settings: Settings | None = None,
    vacancy: VacancyProfile = VACANCY,
):
    time = FakeTime()
    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http:
        limiters = RateLimiters(clock=time.clock, sleep=time.sleep)
        matcher = KevMatcher(settings or _settings(), http, limiters.get("kev"))
        return await matcher.match(vacancy, candidates)


async def _error(handler: Callable[[httpx2.Request], httpx2.Response]) -> AiError:
    with pytest.raises(AiError) as caught:
        await _match(handler, [_candidate()])
    return caught.value


async def test_each_requirement_becomes_a_status_with_kevs_confidence() -> None:
    candidate = _candidate()

    [result] = await _match(FakeKev(), [candidate])

    assert result.candidate_id == candidate.candidate_id
    assert [(r.label, r.must_have, r.status, r.confidence) for r in result.requirements] == [
        ("Diploma diergeneeskunde", True, "met", 0.82),
        ("Ervaring met slachthuistoezicht", False, "unknown", 0.31),
    ]


async def test_one_choice_question_per_requirement_with_the_four_statuses() -> None:
    kev = FakeKev()

    await _match(kev, [_candidate()])

    [body] = kev.bodies()
    assert list(body["questions"]) == ["0", "1"]
    for question, requirement in zip(body["questions"].values(), VACANCY.requirements, strict=True):
        assert question["type"] == "choice"
        assert requirement.label in question["instructions"]
        assert list(question["criteria"]) == ["met", "partial", "unknown", "not_met"]
    request = kev.requests[0]
    assert (request.url, request.headers["Authorization"]) == (f"{KEV_URL}/v1/systemone", "Bearer geheim-test")


async def test_every_candidate_gets_its_own_request() -> None:
    kev = FakeKev()
    candidates = [_candidate(), _candidate(job_title="Inspecteur")]

    results = await _match(kev, candidates)

    assert [result.candidate_id for result in results] == [c.candidate_id for c in candidates]
    assert len(kev.requests) == 2


async def test_kev_sees_only_work_data() -> None:
    kev = FakeKev()

    await _match(kev, [_candidate()])

    state = kev.bodies()[0]["state"]
    assert state == (
        "Functie: Dierenarts\nOrganisatie: Praktijk Voorbeeld\nOpleiding: Diergeneeskunde (fictief)\n"
        "Profiel:\nDierenarts sinds 2015 (verzonnen profiel)."
    )


def test_long_profile_is_cut_off() -> None:
    state = build_state(_candidate(profile_text="x" * (MAX_STATE_CHARS * 2)))

    assert len(state) == MAX_STATE_CHARS


async def test_without_requirements_nobody_is_asked() -> None:
    kev = FakeKev()
    vacancy = VacancyProfile(vacancy_title="Dierenarts", search_terms=["Dierenarts"])

    assert await _match(kev, [_candidate()], vacancy=vacancy) == []
    assert kev.requests == []


async def test_no_authorization_header_without_a_key() -> None:
    kev = FakeKev()

    await _match(kev, [_candidate()], settings=_settings(kev_api_key=None))

    assert "Authorization" not in kev.requests[0].headers


@pytest.mark.parametrize(
    ("kev", "kind", "message"),
    [
        (FakeKev(status=401), AiErrorKind.NOT_CONFIGURED, "KEV_API_KEY"),
        (FakeKev(status=422), AiErrorKind.BAD_RESPONSE, "HTTP 422"),
        (FakeKev(answer={"answers": "geen"}), AiErrorKind.BAD_RESPONSE, "geen geldig antwoord"),
        (FakeKev(answer={"answers": {"0": {"choice": "met", "confidence": 0.9}}}), AiErrorKind.BAD_RESPONSE, "geldig"),
        (
            FakeKev(answer={"answers": {str(i): {"choice": "ja", "confidence": 0.9} for i in range(2)}}),
            AiErrorKind.BAD_RESPONSE,
            "geldig",
        ),
    ],
)
async def test_errors_become_a_dutch_ai_error(kev: FakeKev, kind: AiErrorKind, message: str) -> None:
    error = await _error(kev)

    assert (error.kind, message in error.message) == (kind, True)


async def test_unreachable_kev() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("geweigerd", request=request)

    error = await _error(handler)

    assert error.kind == AiErrorKind.UNREACHABLE


async def test_matcher_is_kev_only_when_kev_url_is_set() -> None:
    async with httpx2.AsyncClient() as http:
        assert isinstance(build_matcher(_settings(), http, RateLimiters()), KevMatcher)
        assert isinstance(build_matcher(_settings(kev_url=None), http, RateLimiters()), NullMatcher)
        assert build_matcher(_settings(kev_model="kev-4b"), http, RateLimiters()).model_version == "kev-4b"
