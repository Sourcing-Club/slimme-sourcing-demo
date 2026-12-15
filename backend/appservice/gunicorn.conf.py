"""Instellingen van gunicorn op Azure App Service. gunicorn leest dit bestand vanzelf uit de werkmap.

Eén proces met de ASGI-worker van uvicorn: één proces = één gedeelde limiet per externe dienst (zie backend/Dockerfile).
Voor het starten wordt de database bijgewerkt (alembic), net als in het Docker-image.
"""

import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
VENDOR = ROOT / "vendor"
sys.path.insert(0, str(VENDOR))


def _database_url_from_azure() -> None:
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


_database_url_from_azure()

bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"
workers = 1
worker_class = "uvicorn.workers.UvicornWorker"
timeout = 600
forwarded_allow_ips = "*"
accesslog = None


def on_starting(server):  # noqa: ARG001 - vaste naam en argument van gunicorn
    """Database bijwerken voordat de app start."""
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(VENDOR), str(ROOT)])}
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT, env=env, check=True)
