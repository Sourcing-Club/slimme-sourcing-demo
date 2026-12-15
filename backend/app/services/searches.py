"""Een zoekopdracht uitvoeren: alle gekozen bronnen tegelijk, elk met een eigen time-out, en daarna samenvoegen.

Valt een bron uit, dan blijven de resultaten van de andere zichtbaar, met een melding bij die bron (AOE §3.2).
De zoekopdracht loopt op de achtergrond in het backendproces; de frontend vraagt de status op (202 + pollen).
"""

import asyncio
import logging
import time
import uuid
from collections.abc import Coroutine
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.ai.openwebui import AiError, OpenWebUIClient
from app.ai.vacancy import analyze_vacancy
from app.core.config import Settings
from app.core.text import minutes_text
from app.db import models
from app.schemas.searches import Region
from app.schemas.vacancies import VacancyProfile
from app.services.cache import SourceCache
from app.services.error_log import ErrorLog
from app.services.matching import CandidateForMatching, Matcher, MatchResult, NullMatcher, match_group, match_score
from app.services.merge import MergedProfile, country_of, merge_results
from app.services.source_runner import run_source
from app.sources.base import SearchContext, Source, SourceError, SourceOptions, SourceResult

logger = logging.getLogger(__name__)

INTERRUPTED = "Onderbroken: de backend is opnieuw gestart. Start de zoekopdracht opnieuw."
UNEXPECTED = "Er ging iets mis bij deze zoekmethode."
STALLED = "Onderbroken door een storing. Start de zoekopdracht opnieuw."
# Titel op scherm 2 en 4 zolang het taalmodel de vacature nog analyseert.
PENDING_TITLE = "Vacature wordt geanalyseerd"
ANALYSIS_FAILED = "De vacature kon niet worden geanalyseerd."
# Een zoekopdracht is na hooguit SOURCE_TIMEOUT_SECONDS (max. 10 minuten) klaar. Staat hij na een half uur nog op
# 'running', dan is hij blijven hangen, bijv. omdat de database weg was toen hij klaar was.
STALLED_AFTER = timedelta(minutes=30)


class SearchJobs:
    """Zoekopdrachten die op de achtergrond lopen, in dit proces."""

    def __init__(self) -> None:
        self._tasks: set[asyncio.Task[None]] = set()

    def start(self, coroutine: Coroutine[Any, Any, None]) -> None:
        # create_task neemt de context mee, dus ook het correlationId van het verzoek dat hem startte.
        task = asyncio.create_task(coroutine)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def wait(self) -> None:
        """Wacht tot alles klaar is (voor tests)."""
        # Alleen op taken die nog lopen: gather op taken die al klaar zijn geeft de loop niet vrij, dus dan zou de
        # callback die ze uit _tasks haalt nooit draaien.
        while pending := [task for task in self._tasks if not task.done()]:
            await asyncio.gather(*pending, return_exceptions=True)

    async def stop(self) -> None:
        """Bij afsluiten: lopende zoekopdrachten afbreken. Bij de volgende start staan ze op 'failed'."""
        for task in list(self._tasks):
            task.cancel()
        await asyncio.gather(*list(self._tasks), return_exceptions=True)


@dataclass
class SearchRuntime:
    """Alles wat een zoekopdracht op de achtergrond nodig heeft. Eén exemplaar per proces (app.state)."""

    settings: Settings
    session_factory: async_sessionmaker[AsyncSession]
    context: SearchContext
    cache: SourceCache | None
    jobs: SearchJobs
    error_log: ErrorLog
    # Beoordeelt de kandidaten op de eisen uit het zoekprofiel (app/services/matching.py).
    matcher: Matcher = field(default_factory=NullMatcher)


@dataclass(frozen=True)
class SourcePlan:
    source: Source
    options: SourceOptions


async def start_search(
    runtime: SearchRuntime,
    ai: OpenWebUIClient,
    db: AsyncSession,
    user: models.User,
    text: str,
    region: Region,
    sources: list[Source],
) -> models.Search:
    """Slaat de zoekopdracht op (status 'running', per bron ook) en start hem op de achtergrond: eerst maakt het
    taalmodel het zoekprofiel uit de vacature, daarna zoeken de bronnen ermee.

    Er zit (nog) geen controle door de recruiter tussen analyse en zoeken. Tot de analyse klaar is, heeft de
    zoekopdracht een voorlopige titel en geen profiel (`criteria`).
    """
    now = datetime.now(UTC)
    search = models.Search(
        id=uuid.uuid4(),
        user_id=user.id,
        vacancy_title=PENDING_TITLE,
        criteria=None,
        region=region,
        status="running",
        candidate_count=0,
        created_at=now,
        expires_at=now + timedelta(days=runtime.settings.retention_search_days),
    )
    db.add(search)
    for position, source in enumerate(sources):
        db.add(models.SearchSource(search_id=search.id, source_id=source.id, position=position, status="running"))
    await db.commit()
    logger.info(
        "Zoekopdracht gestart",
        extra={
            "fields": {
                "event": "search.started",
                "searchId": str(search.id),
                "userId": str(user.id),
                "region": region,
                "methodIds": [source.id for source in sources],
            }
        },
    )
    runtime.jobs.start(analyze_then_search(runtime, ai, search.id, text, region, sources))
    return search


async def analyze_then_search(
    runtime: SearchRuntime,
    ai: OpenWebUIClient,
    search_id: uuid.UUID,
    text: str,
    region: Region,
    sources: list[Source],
) -> None:
    """Laat het taalmodel het zoekprofiel maken, slaat het op bij de zoekopdracht en zoekt er dan mee.

    Lukt de analyse niet, dan staat de zoekopdracht op 'failed' met de reden bij elke bron (scherm 4) en in het
    foutenlog (scherm 8).
    """
    try:
        outcome = await analyze_vacancy(ai, text, region)
    except AiError as exc:
        await runtime.error_log.record("ai.failed", f"Taalmodel: {exc.message}")
        await _mark_failed(runtime, search_id, f"{ANALYSIS_FAILED} {exc.message}")
        return
    except Exception as exc:
        logger.exception("Analyse van de vacature mislukt", extra={"fields": {"event": "ai.unhandled_error"}})
        await runtime.error_log.record(
            "ai.failed", f"Analyse van de vacature mislukt door een onverwachte fout ({type(exc).__name__})."
        )
        await _mark_failed(runtime, search_id, ANALYSIS_FAILED)
        return
    vacancy = outcome.profile
    try:
        async with runtime.session_factory() as db:
            search = await db.get(models.Search, search_id)
            if search is None:  # intussen verwijderd
                return
            search.vacancy_title = vacancy.vacancy_title
            search.criteria = vacancy.model_dump(mode="json")
            await db.commit()
    except Exception:
        logger.exception("Zoekprofiel opslaan mislukt", extra={"fields": {"event": "search.unhandled_error"}})
        await _mark_failed(runtime, search_id)
        return
    logger.info(
        "Zoekprofiel klaar, bronnen zoeken",
        extra={
            "fields": {
                "event": "search.profile_ready",
                "searchId": str(search_id),
                "model": outcome.model_version,
                "searchTermCount": len(vacancy.search_terms),
                "requirementCount": len(vacancy.requirements),
            }
        },
    )
    plans = [SourcePlan(source=source, options=source.options_for_vacancy(vacancy, region)) for source in sources]
    await execute_search(runtime, search_id, plans, vacancy)


async def execute_search(
    runtime: SearchRuntime, search_id: uuid.UUID, plans: list[SourcePlan], vacancy: VacancyProfile
) -> None:
    started = time.perf_counter()
    stored: list[CandidateForMatching] = []
    try:
        outcomes = await asyncio.gather(*(_run_plan(runtime, search_id, plan) for plan in plans))
        found = [(plan.source.id, result) for plan, result in zip(plans, outcomes, strict=True) if result is not None]
        status, stored = await _store_candidates(runtime, search_id, merge_results(found), succeeded=bool(found))
    except Exception as exc:
        logger.exception("Zoekopdracht mislukt", extra={"fields": {"event": "search.unhandled_error"}})
        await runtime.error_log.record(
            "search.unhandled_error", f"Zoekopdracht mislukt door een onverwachte fout ({type(exc).__name__})."
        )
        status, stored = await _mark_failed(runtime, search_id), []
    count = len(stored)
    if status == "running":  # de kandidaten staan klaar en worden nu beoordeeld
        status = await _match(runtime, search_id, vacancy, stored)
    logger.info(
        "Zoekopdracht klaar",
        extra={
            "fields": {
                "event": "search.finished",
                "searchId": str(search_id),
                "status": status,
                "candidateCount": count,
                "durationMs": round((time.perf_counter() - started) * 1000, 1),
            }
        },
    )


async def _run_plan(runtime: SearchRuntime, search_id: uuid.UUID, plan: SourcePlan) -> SourceResult | None:
    """Eén bron, met time-out. De status van die bron staat meteen in de database (zichtbaar op scherm 4).

    Faalt de bron, dan komt dat ook in het foutenlog van scherm 8. Een waarschuwing (bijv. één zoekmachine werkte
    niet, maar er zijn wel resultaten) niet: die ziet de recruiter bij de zoekopdracht.
    """
    timeout = runtime.settings.source_timeout_seconds
    result: SourceResult | None = None
    # (soort fout, melding voor de beheerder) als de bron faalt.
    failure: tuple[str, str] | None = None
    try:
        result = await asyncio.wait_for(
            run_source(plan.source, plan.options, runtime.context, runtime.cache), timeout=timeout
        )
        message = " ".join(result.warnings) or None
    except SourceError as exc:
        message = exc.message
        failure = ("source.failed", exc.message)
    except TimeoutError:
        message = f"{plan.source.name} reageerde niet binnen {minutes_text(timeout)}."
        failure = ("source.timeout", f"Geen antwoord binnen {minutes_text(timeout)}.")
        logger.warning("Bron te laat", extra={"fields": {"event": "source.timeout", "source": plan.source.id}})
    except Exception as exc:
        message = UNEXPECTED
        failure = ("source.unhandled_error", f"Onverwachte fout ({type(exc).__name__}).")
        logger.exception("Onverwachte fout bij een bron", extra={"fields": {"event": "source.unhandled_error"}})

    async with runtime.session_factory() as db:
        row = await db.get(models.SearchSource, (search_id, plan.source.id))
        if row is not None:
            row.status = "done" if result is not None else "failed"
            row.message = message[:500] if message else None
            row.candidate_count = len(result.profiles) if result else 0
            row.query = result.query if result else None
            row.cost_usd = result.cost_usd if result else None
            row.from_cache = result.from_cache if result else False
            row.finished_at = datetime.now(UTC)
        if failure is not None:
            event, detail = failure
            db.add(runtime.error_log.entry(event, f"{plan.source.name}: {detail}", source_id=plan.source.id))
        await db.commit()
    return result


async def _store_candidates(
    runtime: SearchRuntime, search_id: uuid.UUID, merged: list[MergedProfile], *, succeeded: bool
) -> tuple[str, list[CandidateForMatching]]:
    """Slaat de kandidaten op en geeft ze terug in de vorm voor de matcher (zonder naam, woonplaats of links).

    Worden de kandidaten daarna beoordeeld, dan blijft de zoekopdracht op 'running' tot dat klaar is.
    """
    matching = succeeded and bool(merged) and runtime.matcher.model_version is not None
    now = datetime.now(UTC)
    expires_at = now + timedelta(days=runtime.settings.retention_candidate_days)
    stored: list[CandidateForMatching] = []
    async with runtime.session_factory() as db:
        search = await db.get(models.Search, search_id)
        if search is None:  # intussen verwijderd
            return "failed", []
        for position, item in enumerate(merged):
            profile = item.profile
            candidate = models.Candidate(
                id=uuid.uuid4(),
                search_id=search_id,
                position=position,
                name=profile.name[:200],
                email=profile.email[:254],
                job_title=profile.job_title[:200],
                company=profile.company[:200],
                location=profile.location[:200],
                country=country_of(profile)[:100],
                profile_text=profile.snippet,
                details=profile.details,
                decision="open",
                created_at=now,
                expires_at=expires_at,
            )
            db.add(candidate)
            for source_id, url in item.sources:
                db.add(models.CandidateSource(candidate_id=candidate.id, source_id=source_id, url=url[:2000]))
            stored.append(
                CandidateForMatching(
                    candidate_id=candidate.id,
                    job_title=candidate.job_title,
                    company=candidate.company,
                    profile_text=candidate.profile_text,
                    details=dict(candidate.details),
                )
            )
        search.candidate_count = len(merged)
        if matching:
            search.match_status = "running"
            search.match_model = (runtime.matcher.model_version or "")[:100]
        else:
            search.status = "done" if succeeded else "failed"
            search.finished_at = now
        await db.commit()
        return search.status, stored


async def _match(
    runtime: SearchRuntime, search_id: uuid.UUID, vacancy: VacancyProfile, candidates: list[CandidateForMatching]
) -> str:
    """Laat de matcher de opgeslagen kandidaten beoordelen, slaat dat op en zet de zoekopdracht op 'done'.

    Gooit de matcher een fout of duurt het te lang, dan is de zoekopdracht toch klaar: de recruiter ziet de kandidaten
    dan zonder beoordeling (matchStatus 'failed'). Geeft de status van de zoekopdracht terug.
    """
    started = time.perf_counter()
    timeout = runtime.settings.matching_timeout_seconds
    results: list[MatchResult] = []
    # (event, melding voor de beheerder) als het beoordelen niet lukt.
    failure: tuple[str, str] | None = None
    error_type = ""
    try:
        results = await asyncio.wait_for(runtime.matcher.match(vacancy, candidates), timeout=timeout)
    except TimeoutError:
        error_type = "TimeoutError"
        failure = ("match.timeout", f"Kandidaten beoordelen duurde te lang (meer dan {timeout} seconden).")
    except Exception as exc:
        error_type = type(exc).__name__
        failure = ("match.failed", f"Kandidaten beoordelen mislukt door een onverwachte fout ({error_type}).")
    if failure is not None:
        logger.warning(
            "Matching mislukt",
            extra={"fields": {"event": failure[0], "searchId": str(search_id), "errorType": error_type}},
        )
    try:
        await _store_matches(runtime, search_id, results, failure)
    except Exception as exc:
        # Bijv. de database is weg. De zoekopdracht blijft op 'running' tot het opruimen (fail_stalled).
        logger.error(
            "Beoordeling opslaan lukte niet",
            extra={"fields": {"event": "match.store_failed", "errorType": type(exc).__name__}},
        )
        return "running"
    logger.info(
        "Matching klaar",
        extra={
            "fields": {
                "event": "match.finished",
                "searchId": str(search_id),
                "matchStatus": "failed" if failure else "done",
                "candidateCount": len(candidates),
                "matchedCount": len(results),
                "durationMs": round((time.perf_counter() - started) * 1000, 1),
            }
        },
    )
    return "done"


async def _store_matches(
    runtime: SearchRuntime, search_id: uuid.UUID, results: list[MatchResult], failure: tuple[str, str] | None
) -> None:
    async with runtime.session_factory() as db:
        search = await db.get(models.Search, search_id)
        if search is None:  # intussen verwijderd
            return
        by_id = {result.candidate_id: result for result in results}
        rows = await db.scalars(
            select(models.Candidate).where(
                models.Candidate.search_id == search_id, models.Candidate.id.in_(list(by_id))
            )
        )
        # Een kandidaat die intussen is afgewezen, is weg en wordt dus overgeslagen.
        for candidate in rows:
            requirements = by_id[candidate.id].requirements
            candidate.requirements = [asdict(requirement) for requirement in requirements]
            candidate.score = match_score(requirements)
            candidate.match_group = match_group(requirements)
        search.status = "done"
        search.match_status = "failed" if failure else "done"
        search.finished_at = datetime.now(UTC)
        if failure is not None:
            db.add(runtime.error_log.entry(*failure))
        await db.commit()


async def _mark_failed(runtime: SearchRuntime, search_id: uuid.UUID, message: str = UNEXPECTED) -> str:
    try:
        async with runtime.session_factory() as db:
            await db.execute(
                update(models.SearchSource)
                .where(models.SearchSource.search_id == search_id, models.SearchSource.status == "running")
                .values(status="failed", message=message[:500], finished_at=datetime.now(UTC))
            )
            await db.execute(
                update(models.Search)
                .where(models.Search.id == search_id)
                .values(status="failed", finished_at=datetime.now(UTC))
            )
            await db.commit()
    except Exception as exc:
        # Bijv. de database is weg. Dan blijft de zoekopdracht op 'running' tot het opruimen (fail_stalled).
        logger.error(
            "Zoekopdracht op 'failed' zetten lukte niet",
            extra={"fields": {"event": "search.mark_failed_failed", "errorType": type(exc).__name__}},
        )
    return "failed"


async def fail_stalled(session_factory: async_sessionmaker[AsyncSession], now: datetime | None = None) -> int:
    """Zet zoekopdrachten die na STALLED_AFTER nog op 'running' staan op 'failed'. Draait bij het opruimen."""
    now = now or datetime.now(UTC)
    stalled = (models.Search.status == "running", models.Search.created_at < now - STALLED_AFTER)
    async with session_factory() as db:
        matching = await db.execute(_finish_without_matching(*stalled, now=now))
        await db.execute(
            update(models.SearchSource)
            .where(
                models.SearchSource.status == "running",
                models.SearchSource.search_id.in_(select(models.Search.id).where(*stalled)),
            )
            .values(status="failed", message=STALLED, finished_at=now)
        )
        result = await db.execute(update(models.Search).where(*stalled).values(status="failed", finished_at=now))
        await db.commit()
    count = matching.rowcount + result.rowcount
    if count:
        logger.warning(
            "Hangende zoekopdrachten afgesloten",
            extra={"fields": {"event": "search.stalled", "count": count}},
        )
    return count


def _finish_without_matching(*conditions: Any, now: datetime) -> Any:
    """Liep alleen het beoordelen nog, dan staan de kandidaten er al: klaar, zonder beoordeling ('failed')."""
    return (
        update(models.Search)
        .where(*conditions, models.Search.match_status == "running")
        .values(status="done", match_status="failed", finished_at=now)
    )


async def recover_interrupted(session_factory: async_sessionmaker[AsyncSession]) -> int:
    """Bij het opstarten: zoekopdrachten die nog 'running' zijn, zijn onderbroken door een herstart."""
    now = datetime.now(UTC)
    async with session_factory() as db:
        matching = await db.execute(_finish_without_matching(models.Search.status == "running", now=now))
        await db.execute(
            update(models.SearchSource)
            .where(models.SearchSource.status == "running")
            .values(status="failed", message=INTERRUPTED, finished_at=now)
        )
        result = await db.execute(
            update(models.Search).where(models.Search.status == "running").values(status="failed", finished_at=now)
        )
        await db.commit()
    count = matching.rowcount + result.rowcount
    if count:
        logger.warning(
            "Onderbroken zoekopdrachten afgesloten",
            extra={"fields": {"event": "search.recovered", "count": count}},
        )
    return count
