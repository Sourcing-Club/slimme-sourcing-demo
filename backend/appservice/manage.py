"""Beheer op Azure App Service, via SSH in /home/site/wwwroot: `python manage.py create-user naam@voorbeeld.nl`.

Doet hetzelfde als `python -m app.cli`, maar met de pakketten uit vendor en de database van de wizard.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "vendor"), str(ROOT)]

import azure_env  # noqa: E402

azure_env.apply()

from app.cli import main  # noqa: E402

sys.exit(main())
