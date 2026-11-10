"""Kandidaten: omzetten voor de API en besluiten tellen (scherm 5, 6 en 8)."""

from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import models
from app.schemas.candidates import Candidate, Decision, SourceRef
from app.services.merge import headline, source_label

AMSTERDAM = ZoneInfo("Europe/Amsterdam")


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
            SourceRef(id=source.id, source=source.source_id, label=source_label(source.url), url=source.url)
            for source in sources
        ],
        mail_draft=candidate.mail_draft,
        mail_draft_edited_by_user=candidate.mail_draft_edited_by_user,
    )


def iso_week(moment: datetime) -> str:
    """ISO-week in Nederlandse tijd, bijv. '2026-W46' (docs/backend-contract.md, endpoint 8)."""
    year, week, _ = moment.astimezone(AMSTERDAM).isocalendar()
    return f"{year}-W{week:02d}"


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
