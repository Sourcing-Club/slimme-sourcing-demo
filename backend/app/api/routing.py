"""Hulp voor routers onder /api/v1."""

from typing import Literal

from fastapi import APIRouter, Depends

from app.api.deps import current_user, require_admin
from app.core.errors import PROBLEM_RESPONSES

API_PREFIX = "/api/v1"

# Wie mag de endpoints van een router gebruiken? Standaard alleen ingelogde gebruikers.
Access = Literal["public", "user", "admin"]


def api_router(path: str, *, tag: str, access: Access = "user") -> APIRouter:
    """Router voor /api/v1{path}, met problem+json als fout in de OpenAPI-spec.

    `access`: 'user' (standaard) = alleen ingelogd, anders 401. 'admin' = alleen de beheerder, anders 403.
    'public' = zonder inloggen; alleen voor het inloggen zelf. Zo is afschermen de standaard en vergeet je het niet.

    Het hele voorvoegsel staat op de router zelf en niet in include_router: FastAPI zet bij een geneste router
    alleen het eigen voorvoegsel in de route, en die route komt in de logs (core/middleware.py).
    """
    dependencies = {
        "public": [],
        "user": [Depends(current_user)],
        "admin": [Depends(require_admin)],
    }[access]
    return APIRouter(prefix=f"{API_PREFIX}{path}", tags=[tag], responses=PROBLEM_RESPONSES, dependencies=dependencies)
