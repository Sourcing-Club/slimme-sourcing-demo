"""Zoekopdrachten, in de vorm die de frontend verwacht (scherm 2, #157)."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from app.schemas.base import ApiModel

# Dezelfde namen als `ProgressStatus` in de frontend: bezig, klaar of fout.
SearchStatus = Literal["running", "done", "failed"]


class SearchSummary(ApiModel):
    """Eén zoekopdracht in het overzicht."""

    id: UUID
    vacancy_title: str
    status: SearchStatus
    candidate_count: int
    created_at: datetime
    # Na deze datum verwijdert de backend de zoekopdracht (max. 30 dagen, AOE §5.2).
    expires_at: datetime
