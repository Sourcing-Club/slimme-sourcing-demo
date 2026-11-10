"""Alembic-omgeving: draait de migraties async, met dezelfde database-instellingen als de app."""

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import URL, Connection
from sqlalchemy.ext.asyncio import create_async_engine

import app.db.models  # noqa: F401  (registreert de tabellen in Base.metadata)
from app.core.config import get_settings
from app.db.base import Base

config = context.config

# Logging uit alembic.ini, behalve als de aanroeper (bijv. een test) dat niet wil.
if config.config_file_name is not None and config.attributes.get("configure_logger", True):
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _database_url() -> URL:
    # Een test kan een eigen URL meegeven; anders de instellingen uit .env.
    url = config.attributes.get("database_url")
    return url if url is not None else get_settings().database_url_object()


def run_migrations_offline() -> None:
    """Migraties als SQL-script (`alembic upgrade head --sql`), zonder verbinding met de database."""
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    engine = create_async_engine(_database_url(), poolclass=pool.NullPool)
    async with engine.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_async_migrations())
