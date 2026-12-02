"""Matching: beoordeling per eis, score en groep bij een kandidaat; status en model bij een zoekopdracht.

Revision ID: 7c2e9a4d1f58
Revises: b3664300ab0e
Create Date: 2026-12-02 10:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "7c2e9a4d1f58"
down_revision: str | Sequence[str] | None = "b3664300ab0e"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("searches", sa.Column("match_status", sa.String(length=10), server_default="off", nullable=False))
    op.add_column("searches", sa.Column("match_model", sa.String(length=100), nullable=True))
    op.create_check_constraint(
        op.f("ck_searches_match_status"), "searches", "match_status IN ('off', 'running', 'done', 'failed')"
    )
    op.add_column(
        "candidates",
        sa.Column(
            "requirements",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.add_column("candidates", sa.Column("score", sa.Integer(), nullable=True))
    op.add_column("candidates", sa.Column("match_group", sa.String(length=20), nullable=True))
    op.create_check_constraint(
        op.f("ck_candidates_match_group"),
        "candidates",
        "match_group IN ('proposed', 'little_info', 'fails_requirement')",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_candidates_match_group"), "candidates", type_="check")
    op.drop_column("candidates", "match_group")
    op.drop_column("candidates", "score")
    op.drop_column("candidates", "requirements")
    op.drop_constraint(op.f("ck_searches_match_status"), "searches", type_="check")
    op.drop_column("searches", "match_model")
    op.drop_column("searches", "match_status")
