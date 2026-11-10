"""Beheer (scherm 8): besluiten per week, het foutenlog en het exportlog (docs/backend-contract.md 8, 9 en 10).

Alleen de beheerder; een recruiter krijgt 403. Nergens kandidaatgegevens.
"""

from datetime import UTC, datetime

from sqlalchemy import select

from app.api.deps import DbSession
from app.api.routing import api_router
from app.db import models
from app.schemas.admin import ErrorLogEntry, ExportLogEntry, ModelQualityWeek
from app.services.candidates import recent_weeks

router = api_router("/admin", tag="beheer", access="admin")

WEEKS = 8
ERROR_LIMIT = 20
EXPORT_LIMIT = 50


@router.get("/model-quality", response_model=list[ModelQualityWeek], summary="Besluiten per week")
async def model_quality(db: DbSession) -> list[ModelQualityWeek]:
    """De laatste 8 ISO-weken, oudste eerst, ook weken zonder besluiten. Score en model zijn leeg (geen AI)."""
    weeks = recent_weeks(datetime.now(UTC), WEEKS)
    rows = await db.scalars(select(models.DecisionStat).where(models.DecisionStat.week.in_(weeks)))
    stats = {row.week: row for row in rows}
    answer: list[ModelQualityWeek] = []
    for week in weeks:
        stat = stats.get(week)
        answer.append(
            ModelQualityWeek(
                week=week,
                reviewed_count=stat.reviewed_count if stat else 0,
                approved_count=stat.approved_count if stat else 0,
            )
        )
    return answer


@router.get("/errors", response_model=list[ErrorLogEntry], summary="Laatste fouten")
async def list_errors(db: DbSession) -> list[ErrorLogEntry]:
    """De laatste 20 fouten, nieuwste eerst: bronnen die faalden en onverwachte fouten van de backend."""
    rows = await db.scalars(
        select(models.ErrorLogEntry).order_by(models.ErrorLogEntry.occurred_at.desc()).limit(ERROR_LIMIT)
    )
    return [
        ErrorLogEntry(
            id=row.id,
            occurred_at=row.occurred_at,
            message=row.message,
            correlation_id=row.correlation_id,
            method_id=row.source_id,
        )
        for row in rows
    ]


@router.get("/exports", response_model=list[ExportLogEntry], summary="Wie exporteerde wat")
async def list_exports(db: DbSession) -> list[ExportLogEntry]:
    """De laatste 50 exports, nieuwste eerst: wie, wanneer, welke zoekopdracht en hoeveel kandidaten."""
    rows = await db.scalars(
        select(models.ExportLogEntry).order_by(models.ExportLogEntry.exported_at.desc()).limit(EXPORT_LIMIT)
    )
    return [ExportLogEntry.model_validate(row, from_attributes=True) for row in rows]
