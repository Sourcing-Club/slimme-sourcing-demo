"""Alle endpoints voor de frontend, onder /api/v1 (AGENTS.md §5). Elke router maakt app/api/routing.py."""

from app.api.v1 import search_methods, searches

routers = [searches.router, search_methods.router]
