"""Hulp voor routers onder /api/v1."""

from fastapi import APIRouter

from app.core.errors import PROBLEM_RESPONSES

API_PREFIX = "/api/v1"


def api_router(path: str, *, tag: str) -> APIRouter:
    """Router voor /api/v1{path}, met problem+json als fout in de OpenAPI-spec.

    Het hele voorvoegsel staat op de router zelf en niet in include_router: FastAPI zet bij een geneste router
    alleen het eigen voorvoegsel in de route, en die route komt in de logs (core/middleware.py).
    """
    return APIRouter(prefix=f"{API_PREFIX}{path}", tags=[tag], responses=PROBLEM_RESPONSES)
