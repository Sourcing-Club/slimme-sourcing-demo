"""Kandidaten (#164): bekijken en het besluit van de recruiter (scherm 5 en 6).

Mens beslist (AGENTS.md §3): de backend keurt nooit zelf goed en verstuurt geen mail.
"""

import logging
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select, update

from app.api.deps import CurrentUser, DbSession
from app.api.routing import api_router
from app.core.errors import AppError
from app.db import models
from app.schemas.candidates import Candidate, CandidateUpdate
from app.services.candidates import count_decision, to_schema

logger = logging.getLogger(__name__)

router = api_router("/candidates", tag="kandidaten")


async def own_candidate(
    db: DbSession, candidate_id: UUID, user: models.User, *, for_update: bool = False
) -> models.Candidate:
    """De kandidaat uit een zoekopdracht van deze gebruiker. Anders (of afgewezen en dus weg): 404.

    Met `for_update` blijft de rij vergrendeld tot de commit: een tweede verzoek op dezelfde kandidaat wacht dan, en
    ziet daarna het nieuwe besluit (of dat de kandidaat weg is).
    """
    query = (
        select(models.Candidate)
        .join(models.Search, models.Search.id == models.Candidate.search_id)
        .where(models.Candidate.id == candidate_id, models.Search.user_id == user.id)
    )
    if for_update:
        query = query.with_for_update(of=models.Candidate)
    candidate = await db.scalar(query)
    if candidate is None:
        raise AppError(404)
    return candidate


async def _sources(db: DbSession, candidate_id: UUID) -> list[models.CandidateSource]:
    return list(
        await db.scalars(select(models.CandidateSource).where(models.CandidateSource.candidate_id == candidate_id))
    )


@router.get("/{candidate_id}", response_model=Candidate, summary="Eén kandidaat")
async def get_candidate(candidate_id: UUID, user: CurrentUser, db: DbSession) -> Candidate:
    candidate = await own_candidate(db, candidate_id, user)
    return to_schema(candidate, await _sources(db, candidate.id))


@router.patch("/{candidate_id}", response_model=Candidate, summary="Besluit of mailtekst opslaan")
async def update_candidate(candidate_id: UUID, body: CandidateUpdate, user: CurrentUser, db: DbSession) -> Candidate:
    """Goedkeuren, afwijzen en/of de mailtekst opslaan.

    Afwijzen verwijdert de kandidaat direct (AOE §5.3); het antwoord laat hem nog één keer zien, met 'rejected'.
    Het eerste besluit telt mee voor scherm 8 (alleen aantallen per week). Twee verzoeken tegelijk tellen één keer:
    de kandidaat is vergrendeld tot de commit.
    """
    candidate = await own_candidate(db, candidate_id, user, for_update=True)
    sources = await _sources(db, candidate.id)
    now = datetime.now(UTC)

    if body.mail_draft is not None:
        candidate.mail_draft = body.mail_draft
        candidate.mail_draft_edited_by_user = True

    if body.decision is not None and candidate.decision == "open":
        await count_decision(db, body.decision, now)
    if body.decision == "rejected":
        answer = to_schema(candidate, sources, decision="rejected")
        await db.delete(candidate)
        # In de database zelf aftellen: twee afwijzingen tegelijk in dezelfde zoekopdracht tellen dan allebei.
        await db.execute(
            update(models.Search)
            .where(models.Search.id == candidate.search_id)
            .values(candidate_count=func.greatest(models.Search.candidate_count - 1, 0))
        )
        await db.commit()
        _log(user, candidate_id, "rejected")
        return answer
    if body.decision == "approved" and candidate.decision != "approved":
        candidate.decision = "approved"
        candidate.decided_at = now
        _log(user, candidate_id, "approved")

    await db.commit()
    return to_schema(candidate, sources)


def _log(user: models.User, candidate_id: UUID, decision: str) -> None:
    # Alleen id's: geen naam of profiel van de kandidaat in de log.
    logger.info(
        "Besluit over een kandidaat",
        extra={
            "fields": {
                "event": "candidate.decided",
                "candidateId": str(candidate_id),
                "userId": str(user.id),
                "decision": decision,
            }
        },
    )
