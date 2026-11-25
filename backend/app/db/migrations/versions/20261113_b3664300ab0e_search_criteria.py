"""Zoekprofiel bij een zoekopdracht: functie, eisen en opleiding uit de vacature (stap 1 van zoeken op een vacature).

Revision ID: b3664300ab0e
Revises: 5b16d6f6deaf
Create Date: 2026-11-13 10:12:41.512113

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "b3664300ab0e"
down_revision: str | Sequence[str] | None = "5b16d6f6deaf"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("searches", sa.Column("criteria", postgresql.JSONB(astext_type=sa.Text()), nullable=True))


def downgrade() -> None:
    op.drop_column("searches", "criteria")
