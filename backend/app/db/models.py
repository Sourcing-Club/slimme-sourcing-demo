"""Databasemodellen. Elke wijziging hier krijgt een migratie: alembic revision --autogenerate -m "..."."""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    Uuid,
    false,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def _now() -> datetime:
    return datetime.now(UTC)


class SourceCacheEntry(Base):
    """Opgeslagen antwoord van een bron, zodat een herhaalde zoekopdracht geen tegoed kost (services/cache.py).

    Bevat persoonsgegevens (openbare profielen). Verloopt na CACHE_TTL_DAYS en wordt daarna verwijderd.
    """

    __tablename__ = "source_cache"

    # sha256 van bron, zoekmachine en opties.
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)


class User(Base):
    """Medewerker die inlogt: recruiter of beheerder (AOE §5.3, 'Gebruiker'). Geen kandidaatgegevens."""

    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('recruiter', 'admin')", name="role"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # Altijd in kleine letters, zodat inloggen niet hoofdlettergevoelig is (services/auth.py).
    email: Mapped[str] = mapped_column(String(254), unique=True)
    # Argon2id-hash. Het wachtwoord zelf slaan we nooit op.
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20))
    # Een beheerder kan een account uitzetten (scherm 8) zonder het te verwijderen.
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class UserSession(Base):
    """Ingelogde sessie, max. 8 uur. In de cookie staat een willekeurig token; hier alleen de sha256 ervan."""

    __tablename__ = "sessions"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class Search(Base):
    """Zoekopdracht van een recruiter (AOE §5.3: ZoekOpdracht en Vacature samen). Max. 30 dagen bewaard."""

    __tablename__ = "searches"
    __table_args__ = (
        CheckConstraint("region IN ('nl', 'eu')", name="region"),
        CheckConstraint("status IN ('running', 'done', 'failed')", name="status"),
        CheckConstraint("match_status IN ('off', 'running', 'done', 'failed')", name="match_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # Alleen de titel van de vacature. De tekst zelf bewaren we niet: daar kan bijv. een contactpersoon in staan.
    vacancy_title: Mapped[str] = mapped_column(String(200))
    # Het zoekprofiel (functie, eisen, opleiding; schemas/vacancies.py): over de vacature, niet over personen.
    criteria: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    region: Mapped[str] = mapped_column(String(2))
    status: Mapped[str] = mapped_column(String(10), default="running")
    candidate_count: Mapped[int] = mapped_column(Integer, default=0)
    # Het beoordelen van de kandidaten (services/matching.py). Zolang dat 'running' is, is `status` dat ook.
    match_status: Mapped[str] = mapped_column(String(10), default="off", server_default="off")
    # Welk model beoordeelde, bijv. 'kev-4b' (voor modeldrift op scherm 8). Leeg als de matching uit stond.
    match_model: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class SearchSource(Base):
    """Status van één bron binnen een zoekopdracht (scherm 4). Zonder persoonsgegevens."""

    __tablename__ = "search_sources"
    __table_args__ = (CheckConstraint("status IN ('running', 'done', 'failed')", name="status"),)

    search_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("searches.id", ondelete="CASCADE"), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(40), primary_key=True)
    # Volgorde zoals de recruiter de methoden koos.
    position: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(10), default="running")
    candidate_count: Mapped[int] = mapped_column(Integer, default=0)
    # Nederlandse melding bij een fout of waarschuwing (bijv. 'Zoekmachine Bing werkte niet').
    message: Mapped[str | None] = mapped_column(String(500))
    # De zoekopdracht zoals die naar de dienst ging (voor de CSV-export). Nooit loggen.
    query: Mapped[str | None] = mapped_column(Text)
    cost_usd: Mapped[float | None] = mapped_column(Float)
    from_cache: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Candidate(Base):
    """Gevonden kandidaat (AOE §5.3). Max. 28 dagen bewaard; een afgewezen kandidaat wordt direct verwijderd."""

    __tablename__ = "candidates"
    __table_args__ = (
        CheckConstraint("decision IN ('open', 'approved')", name="decision"),
        CheckConstraint("match_group IN ('proposed', 'little_info', 'fails_requirement')", name="match_group"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    search_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("searches.id", ondelete="CASCADE"), index=True)
    # Volgorde waarin de bronnen de kandidaten vonden.
    position: Mapped[int] = mapped_column(Integer, default=0)
    name: Mapped[str] = mapped_column(String(200))
    # Openbaar e-mailadres uit de bron (ORCID), zodat de recruiter contact kan opnemen. Leeg als onbekend.
    # Gaat nooit naar het taalmodel en nooit in de logs.
    email: Mapped[str] = mapped_column(String(254), default="", server_default="")
    job_title: Mapped[str] = mapped_column(String(200))
    company: Mapped[str] = mapped_column(String(200))
    location: Mapped[str] = mapped_column(String(200))
    country: Mapped[str] = mapped_column(String(100))
    profile_text: Mapped[str] = mapped_column(Text)
    # Overige profielgegevens van de bronnen, met een Nederlands label ('biografie als JSON', AOE §5.3).
    details: Mapped[dict[str, str]] = mapped_column(JSONB, default=dict)
    # Beoordeling per eis uit het zoekprofiel (services/matching.py: label, must_have, status, confidence).
    requirements: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"))
    # Percentage gehaalde harde eisen en de groep op scherm 5. Leeg zonder beoordeling.
    score: Mapped[int | None] = mapped_column(Integer)
    match_group: Mapped[str | None] = mapped_column(String(20))
    decision: Mapped[str] = mapped_column(String(10), default="open")
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    mail_draft: Mapped[str | None] = mapped_column(Text)
    mail_draft_edited_by_user: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class CandidateSource(Base):
    """Waar een kandidaat is gevonden. Na ontdubbelen kan dat in meer bronnen zijn (wijkt af van de ERD)."""

    __tablename__ = "candidate_sources"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    candidate_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("candidates.id", ondelete="CASCADE"), index=True)
    source_id: Mapped[str] = mapped_column(String(40))
    url: Mapped[str] = mapped_column(String(2000))


class DecisionStat(Base):
    """Besluiten per week, voor scherm 8 (GET /admin/model-quality). Alleen aantallen, geen kandidaatgegevens.

    We tellen bij elk besluit, want een afgewezen kandidaat is meteen weg: achteraf tellen kan niet.
    """

    __tablename__ = "decision_stats"

    # ISO-week in Nederlandse tijd, bijv. '2026-W46'.
    week: Mapped[str] = mapped_column(String(8), primary_key=True)
    reviewed_count: Mapped[int] = mapped_column(Integer, default=0)
    approved_count: Mapped[int] = mapped_column(Integer, default=0)


class ErrorLogEntry(Base):
    """Fout voor de beheerder (scherm 8, GET /admin/errors). Bewaard tot RETENTION_LOG_DAYS.

    Alleen een korte Nederlandse melding die de backend zelf maakt (nooit de tekst van een exception), zonder
    persoonsgegevens. Met het correlationId vindt de beheerder dezelfde fout terug in de JSON-log.
    """

    __tablename__ = "error_log"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
    # Soort fout, zoals 'event' in de JSON-log (bijv. 'source.failed').
    event: Mapped[str] = mapped_column(String(50))
    # De zoekmethode, als de fout bij een bron hoort.
    source_id: Mapped[str | None] = mapped_column(String(40))
    message: Mapped[str] = mapped_column(String(500))
    correlation_id: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class ExportLogEntry(Base):
    """Wie wanneer welke kandidatenlijst exporteerde (AVG: verantwoordingsplicht; GET /admin/exports).

    Zonder kandidaatgegevens. Het log blijft langer bewaard dan de zoekopdracht (RETENTION_LOG_DAYS), dus geen
    verwijzingen maar kopieën: ook na het opruimen van de zoekopdracht of het account blijft leesbaar wie wat deed.
    """

    __tablename__ = "export_log"
    __table_args__ = (CheckConstraint("format IN ('json', 'csv')", name="format"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    exported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
    # De medewerker die exporteerde, niet de kandidaat.
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    user_email: Mapped[str] = mapped_column(String(254))
    search_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    vacancy_title: Mapped[str] = mapped_column(String(200))
    # 'json' (scherm 7: de frontend maakt er een Word-bestand van) of 'csv'.
    format: Mapped[str] = mapped_column(String(4))
    candidate_count: Mapped[int] = mapped_column(Integer)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
