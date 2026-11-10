"""Afhankelijkheden voor endpoints: databasesessie, de ingelogde gebruiker en de rol (#156)."""

import logging
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.core.security import SESSION_COOKIE
from app.db.models import User
from app.services.auth import user_for_token

logger = logging.getLogger(__name__)


async def get_db(request: Request) -> AsyncIterator[AsyncSession]:
    """Eén databasesessie per verzoek."""
    async with request.app.state.session_factory() as session:
        yield session


DbSession = Annotated[AsyncSession, Depends(get_db)]


async def current_user(request: Request, db: DbSession) -> User:
    """De ingelogde gebruiker. Zonder geldige sessie: 401 (de frontend stuurt dan door naar /login)."""
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise AppError(401)
    try:
        user = await user_for_token(db, token)
    except SQLAlchemyError as exc:
        # Database weg: geen 'niet ingelogd', maar 'tijdelijk niet beschikbaar'.
        logger.error(
            "Sessie controleren lukt niet",
            extra={"fields": {"event": "auth.session_check_failed", "errorType": type(exc).__name__}},
        )
        raise AppError(503) from None
    if user is None:
        raise AppError(401)
    return user


CurrentUser = Annotated[User, Depends(current_user)]


async def require_admin(user: CurrentUser) -> User:
    """Alleen de beheerder (scherm 8). Een recruiter krijgt 403."""
    if user.role != "admin":
        raise AppError(403)
    return user


AdminUser = Annotated[User, Depends(require_admin)]
