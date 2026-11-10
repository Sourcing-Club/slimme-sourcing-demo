"""Cache van bronantwoorden (source_cache). Bevat persoonsgegevens; verloopt na CACHE_TTL_DAYS.

Revision ID: 824a15dfa954
Revises:
Create Date: 2026-11-06 13:27:23.100814

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "824a15dfa954"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "source_cache",
        sa.Column("key", sa.String(length=64), nullable=False),
        sa.Column("source_id", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.PrimaryKeyConstraint("key", name=op.f("pk_source_cache")),
    )
    op.create_index(op.f("ix_source_cache_expires_at"), "source_cache", ["expires_at"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_source_cache_expires_at"), table_name="source_cache")
    op.drop_table("source_cache")
