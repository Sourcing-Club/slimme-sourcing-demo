"""Opruimen na de bewaartermijn, tegen een echte PostgreSQL (met nep-tijd)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import create_engine, insert, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db import models
from app.services.retention import cleanup

pytestmark = [pytest.mark.db, pytest.mark.anyio]

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)


def _insert(db_url: str, *statements) -> None:
    engine = create_engine(db_url)
    with engine.begin() as connection:
        for statement in statements:
            connection.execute(statement)
    engine.dispose()


def _ids(db_url: str, column) -> set:
    engine = create_engine(db_url)
    with engine.connect() as connection:
        values = {row[0] for row in connection.execute(select(column))}
    engine.dispose()
    return values


def _search(user_id: uuid.UUID, search_id: uuid.UUID, expires_at: datetime, candidate_count: int):
    return insert(models.Search).values(
        id=search_id,
        user_id=user_id,
        vacancy_title="Verzonnen vacature",
        region="nl",
        status="done",
        candidate_count=candidate_count,
        created_at=expires_at - timedelta(days=30),
        expires_at=expires_at,
    )


def _candidate(search_id: uuid.UUID, candidate_id: uuid.UUID, expires_at: datetime):
    return insert(models.Candidate).values(
        id=candidate_id,
        search_id=search_id,
        name="Testpersoon (verzonnen)",
        job_title="",
        company="",
        location="",
        country="",
        profile_text="",
        details={},
        decision="open",
        created_at=expires_at - timedelta(days=28),
        expires_at=expires_at,
    )


def _error(error_id: uuid.UUID, expires_at: datetime):
    return insert(models.ErrorLogEntry).values(
        id=error_id,
        occurred_at=expires_at - timedelta(days=180),
        event="source.failed",
        message="Verzonnen fout",
        correlation_id="test-correlatie",
        expires_at=expires_at,
    )


def _export(user_id: uuid.UUID, search_id: uuid.UUID, export_id: uuid.UUID, expires_at: datetime):
    return insert(models.ExportLogEntry).values(
        id=export_id,
        exported_at=expires_at - timedelta(days=180),
        user_id=user_id,
        user_email="recruiter@example.org",
        search_id=search_id,
        vacancy_title="Verzonnen vacature",
        format="csv",
        candidate_count=1,
        expires_at=expires_at,
    )


async def test_cleanup_removes_only_what_is_past_its_retention(migrated_database_url: str) -> None:
    db_url = migrated_database_url
    user_id = uuid.uuid4()
    old_search, fresh_search = uuid.uuid4(), uuid.uuid4()
    old_candidate, expired_candidate, fresh_candidate = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    old_error, fresh_error, old_export, fresh_export = uuid.uuid4(), uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    _insert(
        db_url,
        insert(models.User).values(id=user_id, email="recruiter@example.org", password_hash="x", role="recruiter"),
        _search(user_id, old_search, NOW - timedelta(minutes=1), 1),
        _search(user_id, fresh_search, NOW + timedelta(days=5), 2),
        _candidate(old_search, old_candidate, NOW + timedelta(days=1)),
        _candidate(fresh_search, expired_candidate, NOW - timedelta(minutes=1)),
        _candidate(fresh_search, fresh_candidate, NOW + timedelta(days=1)),
        insert(models.SourceCacheEntry).values(
            key="a" * 64,
            source_id="linkedin-xray",
            created_at=NOW - timedelta(days=8),
            expires_at=NOW - timedelta(days=1),
            payload={},
        ),
        insert(models.UserSession).values(
            token_hash="b" * 64,
            user_id=user_id,
            created_at=NOW - timedelta(hours=9),
            expires_at=NOW - timedelta(hours=1),
        ),
        _error(old_error, NOW - timedelta(minutes=1)),
        _error(fresh_error, NOW + timedelta(days=90)),
        _export(user_id, old_search, old_export, NOW - timedelta(minutes=1)),
        _export(user_id, old_search, fresh_export, NOW + timedelta(days=90)),
    )
    engine = create_async_engine(db_url)
    try:
        counts = await cleanup(async_sessionmaker(engine, expire_on_commit=False), now=NOW)
    finally:
        await engine.dispose()

    assert counts == {"searches": 1, "candidates": 1, "cache": 1, "sessions": 1, "errors": 1, "exports": 1}
    assert _ids(db_url, models.Search.id) == {fresh_search}
    # De kandidaat van de oude zoekopdracht ging mee (cascade); de verlopen kandidaat ook.
    assert _ids(db_url, models.Candidate.id) == {fresh_candidate}
    # Het aantal in het overzicht klopt weer.
    assert _ids(db_url, models.Search.candidate_count) == {1}
    assert _ids(db_url, models.ErrorLogEntry.id) == {fresh_error}
    # Het exportlog blijft staan als de zoekopdracht al weg is (verantwoordingsplicht).
    assert _ids(db_url, models.ExportLogEntry.id) == {fresh_export}
