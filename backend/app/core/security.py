"""Wachtwoorden en sessietokens (inloggen, #156).

- Wachtwoorden: Argon2id (argon2-cffi). Nooit als platte tekst opslaan of loggen.
- Sessies: een willekeurig token in de cookie, en in de database alleen de sha256 ervan. Een gelekte database is
  dan geen lijst met bruikbare sessies.
"""

import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

SESSION_COOKIE = "sourcing_session"

_hasher = PasswordHasher()
# Bij een onbekend e-mailadres controleren we tegen deze hash. Dan duurt het antwoord even lang als bij een
# verkeerd wachtwoord, en verraadt de tijd niet of een e-mailadres bestaat.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    """True als het wachtwoord bij de hash hoort. Zonder hash (onbekende gebruiker) altijd False, even snel."""
    try:
        matches = _hasher.verify(password_hash or _DUMMY_HASH, password)
    except (VerificationError, InvalidHashError):
        return False
    return matches and password_hash is not None


def needs_rehash(password_hash: str) -> bool:
    """True als de hash met zwakkere instellingen is gemaakt dan nu gelden."""
    return _hasher.check_needs_rehash(password_hash)


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
