"""Omgeving op Azure App Service klaarzetten (gebruikt door application.py, gunicorn.conf.py en manage.py)."""

import json
import os
import shlex
import sys
from pathlib import Path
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


DEFAULTS_FILE = Path(__file__).resolve().parent / "appservice_defaults.json"


def apply_defaults() -> None:
    """Instellingen die de uitrol meegeeft (appservice_defaults.json, gemaakt door de workflow). Geen geheimen.

    Een instelling in Azure zelf gaat voor. Alleen bij ALLOWED_ORIGINS komt de waarde uit het bestand erbij: het adres
    van de frontend van deze omgeving mag altijd, anders weigert de backend elke POST (inloggen) met een 403.
    """
    if not DEFAULTS_FILE.is_file():
        return
    for name, value in json.loads(DEFAULTS_FILE.read_text(encoding="utf-8")).items():
        if name == "ALLOWED_ORIGINS" and os.environ.get(name):
            current = [part.strip() for part in os.environ[name].split(",") if part.strip()]
            extra = [part.strip() for part in value.split(",") if part.strip() and part.strip() not in current]
            os.environ[name] = ",".join(current + extra)
        else:
            os.environ.setdefault(name, value)


def apply() -> None:
    """Gebruik de verbinding van Azure, als er geen eigen database-instelling (DATABASE_URL/POSTGRES_PASSWORD) is."""
    apply_defaults()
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
