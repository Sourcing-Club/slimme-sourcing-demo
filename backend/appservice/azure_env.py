"""Omgeving op Azure App Service klaarzetten (gebruikt door application.py, gunicorn.conf.py en manage.py)."""

import os
import shlex
import sys
from urllib.parse import quote

# Waar Azure de verbinding met PostgreSQL kan neerzetten:
# - als app setting (wizard *Web App + Database* of Service Connector);
# - onder *Connection strings*: dan zet App Service er POSTGRESQLCONNSTR_ of CUSTOMCONNSTR_ voor.
NAMES = ("AZURE_POSTGRESQL_CONNECTIONSTRING",)
PREFIXES = ("POSTGRESQLCONNSTR_", "CUSTOMCONNSTR_")


def find_connection_string() -> str | None:
    for name in NAMES:
        if os.environ.get(name):
            return os.environ[name]
    for key, value in sorted(os.environ.items()):
        if key.startswith(PREFIXES) and value:
            return value
    return None


def to_url(raw: str) -> str:
    """'dbname=.. host=.. port=5432 sslmode=require user=.. password=..' (of al een URL) -> postgresql://-URL."""
    raw = raw.strip()
    if raw.startswith(("postgresql://", "postgres://")):
        return raw
    # Ook het .NET-formaat 'Server=..;Database=..;Port=..;User Id=..;Password=..;Ssl Mode=Require;'.
    # Het libpq-formaat zet een waarde met spaties tussen enkele aanhalingstekens; shlex haalt die weg.
    items = raw.split(";") if ";" in raw else shlex.split(raw)
    parts = {}
    for item in items:
        if "=" in item:
            key, value = item.split("=", 1)
            parts[key.strip().lower().replace(" ", "")] = value.strip()
    user = quote(parts.get("user") or parts.get("userid") or parts.get("username") or "", safe="")
    password = quote(parts.get("password", ""), safe="")
    host = parts.get("host") or parts.get("server") or ""
    port = parts.get("port", "5432")
    db = parts.get("dbname") or parts.get("database") or ""
    sslmode = (parts.get("sslmode") or "require").lower()
    return f"postgresql://{user}:{password}@{host}:{port}/{db}?sslmode={sslmode}"


def apply() -> None:
    """Gebruik de verbinding van Azure, als er geen eigen database-instelling (DATABASE_URL/POSTGRES_PASSWORD) is."""
    if os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_PASSWORD"):
        return
    raw = find_connection_string()
    if raw is None:
        # Alleen namen, geen waarden: daar kan een wachtwoord in staan.
        print(
            "azure_env: geen database-verbinding gevonden. Zet AZURE_POSTGRESQL_CONNECTIONSTRING of DATABASE_URL.",
            file=sys.stderr,
        )
        return
    os.environ["DATABASE_URL"] = to_url(raw)
