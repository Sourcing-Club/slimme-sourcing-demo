"""Inloggen: gebruikers controleren, sessies maken, opzoeken en beëindigen, en een rem op mislukte pogingen."""

import time
from collections import deque
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, needs_rehash, new_session_token, token_hash, verify_password
from app.db.models import User, UserSession


def normalize_email(email: str) -> str:
    return email.strip().casefold()


async def authenticate(db: AsyncSession, email: str, password: str) -> User | None:
    """De gebruiker als e-mailadres en wachtwoord kloppen en het account aan staat; anders None.

    Ook bij een onbekend e-mailadres controleren we een wachtwoord, zodat het antwoord even lang duurt.
    """
    user = await db.scalar(select(User).where(User.email == normalize_email(email)))
    password_ok = verify_password(password, user.password_hash if user else None)
    if user is None or not password_ok or not user.is_active:
        return None
    if needs_rehash(user.password_hash):  # sterkere instellingen dan bij de vorige keer
        user.password_hash = hash_password(password)
    return user


async def create_session(db: AsyncSession, user: User, max_hours: int) -> str:
    """Nieuwe sessie (nooit een oude hergebruiken). Geeft het token voor de cookie; ruimt verlopen sessies op."""
    now = datetime.now(UTC)
    await db.execute(delete(UserSession).where(UserSession.expires_at <= now))
    token = new_session_token()
    db.add(
        UserSession(
            token_hash=token_hash(token),
            user_id=user.id,
            created_at=now,
            expires_at=now + timedelta(hours=max_hours),
        )
    )
    return token


async def user_for_token(db: AsyncSession, token: str) -> User | None:
    """De gebruiker bij een geldige, niet-verlopen sessie van een account dat aan staat."""
    return await db.scalar(
        select(User)
        .join(UserSession, UserSession.user_id == User.id)
        .where(
            UserSession.token_hash == token_hash(token),
            UserSession.expires_at > datetime.now(UTC),
            User.is_active.is_(True),
        )
    )


async def end_session(db: AsyncSession, token: str) -> None:
    await db.execute(delete(UserSession).where(UserSession.token_hash == token_hash(token)))


class LoginThrottle:
    """Rem op mislukte inlogpogingen, per e-mailadres en per IP-adres.

    Na `max_attempts` mislukte pogingen binnen het venster geeft inloggen 429, tot de oudste poging uit het venster
    valt. Per IP-adres mag het 4 keer zo vaak (een kantoor deelt vaak één adres). De tellers staan in het geheugen
    van het backendproces (net als de limiet per bron) en zijn dus weg na een herstart.
    """

    _MAX_KEYS = 10_000  # daarboven ruimen we eerst alles op wat uit het venster is

    def __init__(
        self, max_attempts: int, window_seconds: float, *, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self._limits = {"email": max_attempts, "ip": max_attempts * 4}
        self._window = window_seconds
        self._clock = clock
        self._failures: dict[tuple[str, str], deque[float]] = {}

    def retry_after(self, email: str, ip: str) -> float:
        """0 als inloggen mag; anders het aantal seconden tot het weer mag."""
        now = self._clock()
        waits = []
        for key in self._keys(email, ip):
            attempts = self._recent(key, now)
            if len(attempts) >= self._limits[key[0]]:
                waits.append(attempts[0] + self._window - now)
        return max(waits, default=0.0)

    def failed(self, email: str, ip: str) -> None:
        now = self._clock()
        if len(self._failures) > self._MAX_KEYS:
            for key in list(self._failures):
                self._recent(key, now)
        for key in self._keys(email, ip):
            self._failures.setdefault(key, deque()).append(now)

    def succeeded(self, email: str) -> None:
        # Alleen de teller van het e-mailadres; het IP-adres kan van iemand anders zijn.
        self._failures.pop(("email", normalize_email(email)), None)

    @staticmethod
    def _keys(email: str, ip: str) -> tuple[tuple[str, str], tuple[str, str]]:
        return ("email", normalize_email(email)), ("ip", ip)

    def _recent(self, key: tuple[str, str], now: float) -> deque[float]:
        attempts = self._failures.get(key)
        if attempts is None:
            return deque()
        while attempts and attempts[0] <= now - self._window:
            attempts.popleft()
        if not attempts:
            del self._failures[key]
        return attempts
