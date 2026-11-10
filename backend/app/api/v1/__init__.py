"""Alle endpoints voor de frontend, onder /api/v1 (AGENTS.md §5). Elke router maakt app/api/routing.py."""

from app.api import health
from app.api.v1 import auth, candidates, search_methods, searches

routers = [auth.router, searches.router, candidates.router, search_methods.router, health.v1_router]
