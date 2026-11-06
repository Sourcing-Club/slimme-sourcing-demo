"""Databasemodellen. Elke wijziging hier krijgt een migratie: alembic revision --autogenerate -m "..."."""

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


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
