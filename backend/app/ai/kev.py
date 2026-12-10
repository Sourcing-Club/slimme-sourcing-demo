"""Kandidaten beoordelen met Kev: een lokaal beslismodel (github.com/jaredpalmer/kev, Apache-2.0).

Kev schrijft geen tekst. Het leest één document (de kandidaat) en geeft per vraag een kansverdeling over vaste
antwoorden. Wij stellen per eis uit het zoekprofiel één vraag met vier antwoorden: met, partial, unknown en not_met.
Het meest waarschijnlijke antwoord wordt de status, Kev's `confidence` de zekerheid.

Kev draait als eigen dienst (docker compose --profile ai, zie backend/README.md); er gaat niets naar buiten. Hij ziet
alleen wat in `CandidateForMatching` staat: geen naam, woonplaats of links. In de log komen nooit de vragen of de
antwoorden. Waarom Kev naast het taalmodel in Open WebUI: docs/referentie/modelkeuze-taalmodel.md.
"""

import asyncio
from collections.abc import Sequence
from typing import Any

import httpx2

from app.ai.openwebui import AiError, AiErrorKind
from app.core.config import Settings
from app.core.text import minutes_text
from app.schemas.candidates import RequirementStatus
from app.schemas.vacancies import VacancyProfile
from app.services.http import send_with_retry
from app.services.matching import CandidateForMatching, MatchResult, RequirementMatch
from app.services.rate_limit import ServiceLimiter

# Kev-0.8B en -4B zijn getest tot 8.192 tokens. Een profiel is meestal een kort fragment; dit is ruim genoeg en
# laat plaats voor de vraag zelf (±4 tekens per token).
MAX_STATE_CHARS = 12_000

# De vaste tekst van de vraag in het Engels: Kev is in het Engels getraind. De eis zelf gaat in de taal van de
# vacature mee (besluit 08-12-2026: eerst meten, daarna eventueel vertalen).
_INSTRUCTION = "Based only on this profile, does the candidate meet this requirement: {label}"
_OPTIONS: dict[RequirementStatus, str] = {
    "met": "Yes: the profile shows the candidate meets it",
    "partial": "Partly: the profile shows the candidate meets part of it",
    "unknown": "Unknown: the profile says nothing about it",
    "not_met": "No: the profile shows the candidate does not meet it",
}


class KevMatcher:
    """Beoordeelt elke kandidaat met één verzoek aan Kev: alle eisen als vragen bij hetzelfde profiel.

    Een fout bij één kandidaat stopt het hele beoordelen; de zoekopdracht toont dan alle kandidaten zonder
    beoordeling (services/searches.py, matchStatus 'failed').
    """

    def __init__(self, settings: Settings, http: httpx2.AsyncClient, limiter: ServiceLimiter) -> None:
        self._settings = settings
        self._http = http
        self._limiter = limiter
        self.model_version: str | None = settings.kev_model

    @property
    def _url(self) -> str:
        return (self._settings.kev_url or "").rstrip("/")

    async def match(self, vacancy: VacancyProfile, candidates: Sequence[CandidateForMatching]) -> list[MatchResult]:
        if not vacancy.requirements or not candidates:
            return []
        questions = build_questions(vacancy)
        try:
            async with asyncio.TaskGroup() as group:
                tasks = [group.create_task(self._match_one(vacancy, questions, candidate)) for candidate in candidates]
        except ExceptionGroup as errors:
            # Eén nette fout naar boven, niet een groep: de foutmelding op scherm 8 noemt het soort fout.
            raise errors.exceptions[0] from None
        return [task.result() for task in tasks]

    async def _match_one(
        self, vacancy: VacancyProfile, questions: dict[str, Any], candidate: CandidateForMatching
    ) -> MatchResult:
        answers = await self._ask({"state": build_state(candidate), "questions": questions})
        return MatchResult(candidate_id=candidate.candidate_id, requirements=parse_answers(vacancy, answers))

    async def _ask(self, body: dict[str, Any]) -> dict[str, Any]:
        timeout = self._settings.matching_timeout_seconds
        headers = {}
        if self._settings.kev_api_key is not None:
            headers["Authorization"] = f"Bearer {self._settings.kev_api_key.get_secret_value()}"
        request = self._http.build_request(
            "POST", f"{self._url}/v1/systemone", json=body, headers=headers, timeout=timeout
        )
        try:
            response = await send_with_retry(self._http, self._limiter, request)
        except httpx2.TimeoutException:
            raise AiError(AiErrorKind.TIMEOUT, f"Kev gaf geen antwoord binnen {minutes_text(timeout)}.") from None
        except httpx2.TransportError:
            raise AiError(AiErrorKind.UNREACHABLE, "Kan Kev niet bereiken. Draait de container?") from None
        if response.status_code == 401:
            raise AiError(AiErrorKind.NOT_CONFIGURED, "Kev weigert de sleutel. Klopt KEV_API_KEY?")
        if response.status_code >= 400:
            raise AiError(AiErrorKind.BAD_RESPONSE, f"Kev gaf een fout (HTTP {response.status_code}).")
        try:
            answers = response.json()["answers"]
        except (ValueError, KeyError, TypeError):
            answers = None
        if not isinstance(answers, dict):
            raise AiError(AiErrorKind.BAD_RESPONSE, "Kev gaf geen geldig antwoord.")
        return answers


def build_state(candidate: CandidateForMatching) -> str:
    """Het document voor Kev: alleen beroepsgegevens, ingekort tot MAX_STATE_CHARS."""
    lines = [f"Functie: {candidate.job_title}", f"Organisatie: {candidate.company}"]
    lines += [f"{label}: {value}" for label, value in candidate.details.items()]
    lines += ["Profiel:", candidate.profile_text]
    return "\n".join(lines)[:MAX_STATE_CHARS]


def build_questions(vacancy: VacancyProfile) -> dict[str, Any]:
    """Eén keuzevraag per eis. De sleutel is de plek van de eis in het zoekprofiel; Kev ziet die niet."""
    return {
        str(index): {
            "type": "choice",
            "instructions": _INSTRUCTION.format(label=requirement.label),
            "criteria": dict(_OPTIONS),
        }
        for index, requirement in enumerate(vacancy.requirements)
    }


def parse_answers(vacancy: VacancyProfile, answers: dict[str, Any]) -> list[RequirementMatch]:
    """Kev's antwoorden terug naar de eisen. Ontbreekt er een of klopt de vorm niet, dan is het hele antwoord fout."""
    matches = []
    for index, requirement in enumerate(vacancy.requirements):
        answer = answers.get(str(index))
        status = answer.get("choice") if isinstance(answer, dict) else None
        confidence = answer.get("confidence") if isinstance(answer, dict) else None
        if status not in _OPTIONS or not isinstance(confidence, int | float) or isinstance(confidence, bool):
            raise AiError(AiErrorKind.BAD_RESPONSE, "Kev gaf geen geldig antwoord.")
        matches.append(
            RequirementMatch(
                label=requirement.label,
                must_have=requirement.must_have,
                status=status,
                confidence=min(max(float(confidence), 0.0), 1.0),
            )
        )
    return matches
