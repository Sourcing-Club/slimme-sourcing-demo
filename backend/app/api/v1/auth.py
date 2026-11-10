"""Inloggen (#156): POST /auth/login, POST /auth/logout en GET /auth/me (docs/backend-contract.md 1-3)."""

import logging
import math

from fastapi import Depends, Request, Response

from app.api.deps import CurrentUser, DbSession, current_user
from app.api.routing import api_router
from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import SESSION_COOKIE
from app.core.text import minutes_text
from app.schemas.auth import LoginRequest, User
from app.services.auth import LoginThrottle, authenticate, create_session, end_session

logger = logging.getLogger(__name__)

# Router zonder vaste afscherming: inloggen kan zonder sessie; uitloggen en /me hebben er zelf een nodig.
router = api_router("/auth", tag="inloggen", access="public")

# Dezelfde melding bij een onbekend e-mailadres en een verkeerd wachtwoord: zo verraad je niet of iemand een
# account heeft. Dezelfde tekst als de nep-backend van de frontend.
INVALID_LOGIN = "E-mailadres of wachtwoord klopt niet"


@router.post("/login", response_model=User, summary="Inloggen")
async def login(body: LoginRequest, request: Request, response: Response, db: DbSession) -> User:
    """Controleert e-mailadres en wachtwoord en zet de sessiecookie (HttpOnly, SameSite=Lax, max. 8 uur).

    401 bij een onbekend e-mailadres of een verkeerd wachtwoord (zelfde melding), 429 na te veel mislukte pogingen.
    """
    settings: Settings = request.app.state.settings
    throttle: LoginThrottle = request.app.state.login_throttle
    ip = request.client.host if request.client else "onbekend"

    if (wait := throttle.retry_after(body.email, ip)) > 0:
        logger.warning("Te veel inlogpogingen", extra={"fields": {"event": "auth.login_throttled"}})
        raise AppError(
            429,
            title=f"Te veel inlogpogingen. Probeer het over {minutes_text(wait)} opnieuw.",
            headers={"Retry-After": str(math.ceil(wait))},
        )

    user = await authenticate(db, body.email, body.password)
    if user is None:
        throttle.failed(body.email, ip)
        # Geen e-mailadres in de log: alleen dat het mislukte.
        logger.info("Inloggen mislukt", extra={"fields": {"event": "auth.login_failed"}})
        raise AppError(401, title=INVALID_LOGIN)

    throttle.succeeded(body.email)
    token = await create_session(db, user, settings.session_max_hours)
    await db.commit()
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=settings.session_max_hours * 3600,
        path="/",
        secure=settings.session_cookie_secure,
        httponly=True,
        samesite="lax",
    )
    logger.info("Ingelogd", extra={"fields": {"event": "auth.login", "userId": str(user.id), "role": user.role}})
    return User.from_record(user)


@router.post("/logout", status_code=204, summary="Uitloggen", dependencies=[Depends(current_user)])
async def logout(request: Request, db: DbSession) -> Response:
    """Maakt de sessie ongeldig en wist de cookie. 401 als de sessie al verlopen was."""
    settings: Settings = request.app.state.settings
    await end_session(db, request.cookies[SESSION_COOKIE])
    await db.commit()
    response = Response(status_code=204)
    response.delete_cookie(
        SESSION_COOKIE, path="/", secure=settings.session_cookie_secure, httponly=True, samesite="lax"
    )
    return response


@router.get("/me", response_model=User, summary="Wie is ingelogd?")
async def me(user: CurrentUser) -> User:
    """De ingelogde gebruiker, of 401 zonder geldige sessie."""
    return User.from_record(user)
