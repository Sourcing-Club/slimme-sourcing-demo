"""Databasemodellen. Elke wijziging hier krijgt een migratie: alembic revision --autogenerate -m "..."."""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, String, Uuid, true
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
