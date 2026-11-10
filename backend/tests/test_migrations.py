"""Alembic-migraties tegen een echte PostgreSQL."""

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import make_url

from app.core.config import BACKEND_DIR, DB_DRIVER


@pytest.mark.db
def test_migrations_upgrade_to_head(database_url: str) -> None:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.attributes["database_url"] = make_url(database_url).set(drivername=DB_DRIVER)
    config.attributes["configure_logger"] = False

    command.upgrade(config, "head")
