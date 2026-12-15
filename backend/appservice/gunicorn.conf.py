"""Instellingen van gunicorn op Azure App Service. gunicorn leest dit bestand vanzelf uit de werkmap.

Eén proces met de ASGI-worker van uvicorn: één proces = één gedeelde limiet per externe dienst (zie backend/Dockerfile).
Voor het starten wordt de database bijgewerkt (alembic), net als in het Docker-image.
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENDOR = ROOT / "vendor"
sys.path.insert(0, str(VENDOR))
sys.path.insert(0, str(ROOT))

import azure_env  # noqa: E402

azure_env.apply()

bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"
workers = 1
worker_class = "uvicorn.workers.UvicornWorker"
timeout = 600
forwarded_allow_ips = "*"
accesslog = None


def on_starting(server):  # noqa: ARG001 - vaste naam en argument van gunicorn
    """Database bijwerken voordat de app start."""
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(VENDOR), str(ROOT)])}
    result = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT, env=env, check=False)
    if result.returncode != 0:
        print("gunicorn.conf: database bijwerken (alembic) mislukte; de app start toch.", file=sys.stderr)
    os.environ["SOURCING_DB_MIGRATED"] = "1"  # application.py hoeft het dan niet nog eens te doen
