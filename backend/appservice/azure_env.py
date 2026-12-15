"""Omgeving op Azure App Service klaarzetten (gebruikt door gunicorn.conf.py en manage.py)."""

import os
from urllib.parse import quote


def apply() -> None:
    """Gebruik de verbinding die de wizard *Web App + Database* zette, als er geen eigen database-instelling is.

    AZURE_POSTGRESQL_CONNECTIONSTRING ziet eruit als 'dbname=.. host=.. port=5432 sslmode=require user=.. password=..'.
    """
    raw = os.environ.get("AZURE_POSTGRESQL_CONNECTIONSTRING")
    if not raw or os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_PASSWORD"):
        return
    parts = dict(item.split("=", 1) for item in raw.split() if "=" in item)
    user = quote(parts.get("user", ""), safe="")
    password = quote(parts.get("password", ""), safe="")
    host, port, db = parts.get("host", ""), parts.get("port", "5432"), parts.get("dbname", "")
    sslmode = parts.get("sslmode", "require")
    os.environ["DATABASE_URL"] = f"postgresql://{user}:{password}@{host}:{port}/{db}?sslmode={sslmode}"
