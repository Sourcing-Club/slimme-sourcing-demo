"""Alle endpoints voor de frontend, onder /api/v1 (AGENTS.md §5). Elke router maakt app/api/routing.py."""

from app.api import health
from app.api.v1 import admin, auth, candidates, exports, search_methods, searches, vacancies

routers = [
    auth.router,
    vacancies.router,
    searches.router,
    exports.router,
    candidates.router,
    search_methods.router,
    health.v1_router,
    admin.router,
]
