"""Inloggen: wat de frontend stuurt en terugkrijgt (#156, docs/backend-contract.md endpoint 1-3)."""

from typing import Literal

from pydantic import ConfigDict, Field

from app.db import models
from app.schemas.base import ApiModel

UserRole = Literal["recruiter", "admin"]


class LoginRequest(ApiModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=254)
    # Lange wachtwoorden mogen, maar niet onbeperkt: Argon2 kost per teken tijd.
    password: str = Field(min_length=1, max_length=1024)


class User(ApiModel):
    """De ingelogde gebruiker (GET /auth/me). Alleen wat de interface nodig heeft."""

    id: str
    email: str
    # 'admin' ziet ook scherm 8 (beheer).
    role: UserRole

    @classmethod
    def from_record(cls, user: models.User) -> "User":
        return cls(id=str(user.id), email=user.email, role=user.role)
