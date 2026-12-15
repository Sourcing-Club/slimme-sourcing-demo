"""Openbaar e-mailadres van een kandidaat (uit ORCID), zodat de recruiter contact kan opnemen.

Revision ID: 3f8a1c6e2b90
Revises: 7c2e9a4d1f58
Create Date: 2026-12-08 10:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "3f8a1c6e2b90"
down_revision: str | Sequence[str] | None = "7c2e9a4d1f58"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("candidates", sa.Column("email", sa.String(length=254), server_default="", nullable=False))


def downgrade() -> None:
    op.drop_column("candidates", "email")
