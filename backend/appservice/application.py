"""Startpunt voor Azure App Service (Web App met Publish = Code).

App Service start een Python-app zonder startup command met `gunicorn application:app`. Dit bestand en
gunicorn.conf.py staan in de root van het pakket (zie .github/workflows/acc_sourcing-demo-backend.yml), zodat er
in de portal geen startup command nodig is. In Docker en lokaal wordt dit bestand niet gebruikt.

App Service leest gunicorn.conf.py niet altijd. Dan start gunicorn de gewone (WSGI) worker en niet de worker van
uvicorn. Daarom werkt `app` op twee manieren:
- ASGI (worker van uvicorn, via gunicorn.conf.py): de FastAPI-app zelf.
- WSGI (gewone worker): via a2wsgi. De app draait dan op een eigen event loop in een aparte thread, met startup en
  shutdown (lifespan), zodat zoekopdrachten op de achtergrond gewoon doorlopen.
"""

import asyncio
import atexit
import inspect
import os
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENDOR = ROOT / "vendor"
# De pakketten zitten in het uitrolpakket zelf (map vendor), zodat Azure niets hoeft te installeren.
sys.path.insert(0, str(VENDOR))
sys.path.insert(0, str(ROOT))

import azure_env  # noqa: E402

azure_env.apply()

MIGRATED_FLAG = "SOURCING_DB_MIGRATED"


def migrate() -> None:
    """Database bijwerken (alembic), één keer. gunicorn.conf.py doet dit al als gunicorn dat bestand leest."""
    if os.environ.get(MIGRATED_FLAG):
        return
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(VENDOR), str(ROOT)])}
    result = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT, env=env, check=False)
    # Eén poging per proces. Mislukt het (bijv. de database is al verder dan deze code), dan start de app toch:
    # anders geeft elk verzoek een 500. De fout van alembic staat hierboven in de log.
    os.environ[MIGRATED_FLAG] = "1"
    if result.returncode != 0:
        print("application: database bijwerken (alembic) mislukte; de app start toch.", file=sys.stderr)


from app.main import create_app  # noqa: E402

asgi_app = create_app()
_wsgi_app = None
_wsgi_lock = threading.Lock()


def _start_wsgi():
    """Eigen event loop in een thread, lifespan starten, en a2wsgi eromheen."""
    from a2wsgi import ASGIMiddleware

    migrate()
    loop = asyncio.new_event_loop()
    threading.Thread(target=loop.run_forever, name="asgi-loop", daemon=True).start()
    started = threading.Event()
    stop = asyncio.Event()

    async def run_lifespan() -> None:
        async with asgi_app.router.lifespan_context(asgi_app):
            started.set()
            await stop.wait()

    lifespan = asyncio.run_coroutine_threadsafe(run_lifespan(), loop)
    while not started.wait(0.1):
        if lifespan.done():
            lifespan.result()  # geeft de fout van het opstarten door

    def shutdown() -> None:
        loop.call_soon_threadsafe(stop.set)
        lifespan.result(timeout=10)

    atexit.register(shutdown)
    return ASGIMiddleware(asgi_app, loop=loop)


def app(*args):
    """ASGI (scope, receive, send) of WSGI (environ, start_response)."""
    global _wsgi_app
    if len(args) == 2:
        if _wsgi_app is None:
            with _wsgi_lock:
                if _wsgi_app is None:
                    _wsgi_app = _start_wsgi()
        return _wsgi_app(*args)
    return asgi_app(*args)


# Zo herkent uvicorn `app` als ASGI 3 (async), terwijl gunicorn hem als gewone WSGI-functie kan aanroepen.
inspect.markcoroutinefunction(app)
