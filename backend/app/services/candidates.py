"""Kandidaten: ophalen, omzetten voor de API en besluiten tellen (scherm 5, 6, 7 en 8)."""

import uuid
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import models
from app.schemas.candidates import Candidate, Decision, Requirement, SourceRef
from app.services.matching import RequirementMatch, candidate_explanation, requirement_explanation
from app.services.merge import headline, source_label

AMSTERDAM = ZoneInfo("Europe/Amsterdam")

CandidateRows = list[tuple[models.Candidate, list[models.CandidateSource]]]


async def load_candidates(db: AsyncSession, search_id: uuid.UUID, *, approved_only: bool = False) -> CandidateRows:
    """De kandidaten van een zoekopdracht met hun bronnen, in de volgorde van scherm 5 (zie `_order`)."""
    query = select(models.Candidate).where(models.Candidate.search_id == search_id)
    if approved_only:
        query = query.where(models.Candidate.decision == "approved")
    candidates = sorted((await db.scalars(query)).all(), key=_order)
    rows = await db.scalars(
        select(models.CandidateSource).where(models.CandidateSource.candidate_id.in_([c.id for c in candidates]))
    )
    sources: dict[uuid.UUID, list[models.CandidateSource]] = {}
    for row in rows:
        sources.setdefault(row.candidate_id, []).append(row)
    return [(candidate, sources.get(candidate.id, [])) for candidate in candidates]


def to_schema(
    candidate: models.Candidate, sources: list[models.CandidateSource], decision: Decision | None = None
) -> Candidate:
    """Kandidaat in de vorm van de frontend, met de beoordeling per eis als die er is."""
    requirements = [RequirementMatch(**item) for item in candidate.requirements or []]
    return Candidate(
        id=candidate.id,
        search_id=candidate.search_id,
        name=candidate.name,
        email=candidate.email or "",
        headline=headline(candidate.job_title, candidate.company),
        country=candidate.country,
        location=candidate.location,
        score=candidate.score,
        match_group=candidate.match_group,
        explanation=candidate_explanation(requirements),
        requirements=[
            Requirement(
                id=f"eis-{number}",
                label=requirement.label,
                must_have=requirement.must_have,
                status=requirement.status,
                explanation=requirement_explanation(requirement),
            )
            for number, requirement in enumerate(requirements, start=1)
        ],
        decision=decision or candidate.decision,
        profile_text=candidate.profile_text,
        details=candidate.details or {},
        sources=[
            SourceRef(id=source.id, method_id=source.source_id, label=source_label(source.url), url=source.url)
            for source in sources
        ],
        mail_draft=candidate.mail_draft,
        mail_draft_edited_by_user=candidate.mail_draft_edited_by_user,
    )


_GROUP_ORDER = {"proposed": 0, "little_info": 1, "fails_requirement": 2}


def _order(candidate: models.Candidate) -> tuple[int, int, int, int]:
    """Eerst de groep (voorgesteld, weinig informatie, haalt een eis niet), dan de score, dan het aantal gehaalde
    pluspunten, en dan de volgorde waarin de bronnen ze vonden. Zonder beoordeling is dat alleen die laatste."""
    nice_to_haves = sum(
        1 for item in candidate.requirements or [] if not item.get("must_have") and item.get("status") == "met"
    )
    score = candidate.score if candidate.score is not None else -1
    return (
        _GROUP_ORDER.get(candidate.match_group or "", len(_GROUP_ORDER)),
        -score,
        -nice_to_haves,
        candidate.position,
    )


def _week_label(day: date) -> str:
    year, week, _ = day.isocalendar()
    return f"{year}-W{week:02d}"


def iso_week(moment: datetime) -> str:
    """ISO-week in Nederlandse tijd, bijv. '2026-W46' (docs/backend-contract.md, endpoint 8)."""
    return _week_label(moment.astimezone(AMSTERDAM).date())


def recent_weeks(now: datetime, count: int = 8) -> list[str]:
    """De laatste `count` ISO-weken tot en met deze week, oudste eerst (Nederlandse tijd).

    We rekenen met datums, niet met tijdstippen: zo schuift de overgang naar zomer- of wintertijd geen week op.
    """
    today = now.astimezone(AMSTERDAM).date()
    return [_week_label(today - timedelta(weeks=back)) for back in range(count - 1, -1, -1)]


async def count_decision(db: AsyncSession, decision: str, now: datetime) -> None:
    """Telt een eerste besluit in de week van nu. Alleen aantallen: na afwijzen is de kandidaat weg."""
    approved = 1 if decision == "approved" else 0
    await db.execute(
        insert(models.DecisionStat)
        .values(week=iso_week(now), reviewed_count=1, approved_count=approved)
        .on_conflict_do_update(
            index_elements=[models.DecisionStat.week],
            set_={
                "reviewed_count": models.DecisionStat.reviewed_count + 1,
                "approved_count": models.DecisionStat.approved_count + approved,
            },
        )
    )
