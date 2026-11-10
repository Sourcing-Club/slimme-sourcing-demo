"""Zoekopdrachten, status per bron, kandidaten met hun bronnen, en besluiten per week (stap 5, #164).

Revision ID: 598e800ef90d
Revises: 02b1ded75f4f
Create Date: 2026-11-10 13:01:28.689863

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "598e800ef90d"
down_revision: str | Sequence[str] | None = "02b1ded75f4f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "decision_stats",
        sa.Column("week", sa.String(length=8), nullable=False),
        sa.Column("reviewed_count", sa.Integer(), nullable=False),
        sa.Column("approved_count", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("week", name=op.f("pk_decision_stats")),
    )
    op.create_table(
        "searches",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("vacancy_title", sa.String(length=200), nullable=False),
        sa.Column("region", sa.String(length=2), nullable=False),
        sa.Column("status", sa.String(length=10), nullable=False),
        sa.Column("candidate_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("region IN ('nl', 'eu')", name=op.f("ck_searches_region")),
        sa.CheckConstraint("status IN ('running', 'done', 'failed')", name=op.f("ck_searches_status")),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_searches_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_searches")),
    )
    op.create_index(op.f("ix_searches_expires_at"), "searches", ["expires_at"], unique=False)
    op.create_index(op.f("ix_searches_user_id"), "searches", ["user_id"], unique=False)
    op.create_table(
        "candidates",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("search_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("job_title", sa.String(length=200), nullable=False),
        sa.Column("company", sa.String(length=200), nullable=False),
        sa.Column("location", sa.String(length=200), nullable=False),
        sa.Column("country", sa.String(length=100), nullable=False),
        sa.Column("profile_text", sa.Text(), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("decision", sa.String(length=10), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("mail_draft", sa.Text(), nullable=True),
        sa.Column("mail_draft_edited_by_user", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("decision IN ('open', 'approved')", name=op.f("ck_candidates_decision")),
        sa.ForeignKeyConstraint(
            ["search_id"], ["searches.id"], name=op.f("fk_candidates_search_id_searches"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_candidates")),
    )
    op.create_index(op.f("ix_candidates_expires_at"), "candidates", ["expires_at"], unique=False)
    op.create_index(op.f("ix_candidates_search_id"), "candidates", ["search_id"], unique=False)
    op.create_table(
        "search_sources",
        sa.Column("search_id", sa.Uuid(), nullable=False),
        sa.Column("source_id", sa.String(length=40), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=10), nullable=False),
        sa.Column("candidate_count", sa.Integer(), nullable=False),
        sa.Column("message", sa.String(length=500), nullable=True),
        sa.Column("query", sa.Text(), nullable=True),
        sa.Column("cost_usd", sa.Float(), nullable=True),
        sa.Column("from_cache", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('running', 'done', 'failed')", name=op.f("ck_search_sources_status")),
        sa.ForeignKeyConstraint(
            ["search_id"], ["searches.id"], name=op.f("fk_search_sources_search_id_searches"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("search_id", "source_id", name=op.f("pk_search_sources")),
    )
    op.create_table(
        "candidate_sources",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("candidate_id", sa.Uuid(), nullable=False),
        sa.Column("source_id", sa.String(length=40), nullable=False),
        sa.Column("url", sa.String(length=2000), nullable=False),
        sa.ForeignKeyConstraint(
            ["candidate_id"],
            ["candidates.id"],
            name=op.f("fk_candidate_sources_candidate_id_candidates"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_candidate_sources")),
    )
    op.create_index(op.f("ix_candidate_sources_candidate_id"), "candidate_sources", ["candidate_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_candidate_sources_candidate_id"), table_name="candidate_sources")
    op.drop_table("candidate_sources")
    op.drop_table("search_sources")
    op.drop_index(op.f("ix_candidates_search_id"), table_name="candidates")
    op.drop_index(op.f("ix_candidates_expires_at"), table_name="candidates")
    op.drop_table("candidates")
    op.drop_index(op.f("ix_searches_user_id"), table_name="searches")
    op.drop_index(op.f("ix_searches_expires_at"), table_name="searches")
    op.drop_table("searches")
    op.drop_table("decision_stats")
