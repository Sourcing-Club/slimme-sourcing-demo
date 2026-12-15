"""Startpunt voor Azure App Service (Web App met Publish = Code).

App Service start een Python-app zonder startup command met `gunicorn application:app`. Dit bestand en
gunicorn.conf.py staan in de root van het pakket (zie .github/workflows/acc_sourcing-demo-backend.yml), zodat er
in de portal geen startup command nodig is. In Docker en lokaal wordt dit bestand niet gebruikt.
"""

import sys
from pathlib import Path

# De pakketten zitten in het uitrolpakket zelf (map vendor), zodat Azure niets hoeft te installeren.
sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))

from app.main import create_app  # noqa: E402

app = create_app()
