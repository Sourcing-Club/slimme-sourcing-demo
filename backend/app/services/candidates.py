"""Kandidaten: ophalen, omzetten voor de API en besluiten tellen (scherm 5, 6, 7 en 8)."""

import uuid
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import models
from app.schemas.candidates import Candidate, Decision, SourceRef
from app.services.merge import headline, source_label

AMSTERDAM = ZoneInfo("Europe/Amsterdam")

CandidateRows = list[tuple[models.Candidate, list[models.CandidateSource]]]


async def load_candidates(db: AsyncSession, search_id: uuid.UUID, *, approved_only: bool = False) -> CandidateRows:
    """De kandidaten van een zoekopdracht met hun bronnen, in de volgorde waarin de bronnen ze vonden."""
    query = select(models.Candidate).where(models.Candidate.search_id == search_id)
    if approved_only:
        query = query.where(models.Candidate.decision == "approved")
    candidates = (await db.scalars(query.order_by(models.Candidate.position))).all()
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
    """Kandidaat in de vorm van de frontend. De AI-velden blijven leeg: geen geschiktheidsscore (besluit 1)."""
    return Candidate(
        id=candidate.id,
        search_id=candidate.search_id,
        name=candidate.name,
        headline=headline(candidate.job_title, candidate.company),
        country=candidate.country,
        location=candidate.location,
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
