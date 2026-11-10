"""Foutenlog en exportlog voor scherm 8 (stap 5 deel 2, #164). Zonder kandidaatgegevens.

Revision ID: 5b16d6f6deaf
Revises: 598e800ef90d
Create Date: 2026-11-10 13:30:51.253277

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "5b16d6f6deaf"
down_revision: str | Sequence[str] | None = "598e800ef90d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "error_log",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("event", sa.String(length=50), nullable=False),
        sa.Column("source_id", sa.String(length=40), nullable=True),
        sa.Column("message", sa.String(length=500), nullable=False),
        sa.Column("correlation_id", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_error_log")),
    )
    op.create_index(op.f("ix_error_log_expires_at"), "error_log", ["expires_at"], unique=False)
    op.create_index(op.f("ix_error_log_occurred_at"), "error_log", ["occurred_at"], unique=False)
    op.create_table(
        "export_log",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("exported_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("user_email", sa.String(length=254), nullable=False),
        sa.Column("search_id", sa.Uuid(), nullable=False),
        sa.Column("vacancy_title", sa.String(length=200), nullable=False),
        sa.Column("format", sa.String(length=4), nullable=False),
        sa.Column("candidate_count", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("format IN ('json', 'csv')", name=op.f("ck_export_log_format")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_export_log")),
    )
    op.create_index(op.f("ix_export_log_expires_at"), "export_log", ["expires_at"], unique=False)
    op.create_index(op.f("ix_export_log_exported_at"), "export_log", ["exported_at"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_export_log_exported_at"), table_name="export_log")
    op.drop_index(op.f("ix_export_log_expires_at"), table_name="export_log")
    op.drop_table("export_log")
    op.drop_index(op.f("ix_error_log_occurred_at"), table_name="error_log")
    op.drop_index(op.f("ix_error_log_expires_at"), table_name="error_log")
    op.drop_table("error_log")
