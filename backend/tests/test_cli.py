"""Gebruikers aanmaken vanaf de opdrachtregel (python -m app.cli)."""

import io

import pytest
from sqlalchemy import create_engine, select

from app.cli import main
from app.db import models

pytestmark = pytest.mark.db


@pytest.fixture
def db_url(migrated_database_url: str, monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setenv("DATABASE_URL", migrated_database_url)
    monkeypatch.delenv("SEED_PASSWORD", raising=False)
    return migrated_database_url


def _users(db_url: str) -> list[tuple[str, str, str]]:
    engine = create_engine(db_url)
    with engine.connect() as connection:
        rows = connection.execute(
            select(models.User.email, models.User.role, models.User.password_hash).order_by(models.User.email)
        ).all()
    engine.dispose()
    return [tuple(row) for row in rows]


def test_create_user_with_password_from_stdin(db_url: str, monkeypatch, capsys) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("test-wachtwoord\n"))

    assert main(["create-user", "Nieuw@Example.org", "--role", "admin", "--password-stdin"]) == 0

    [(email, role, password_hash)] = _users(db_url)
    assert (email, role) == ("nieuw@example.org", "admin")
    assert password_hash.startswith("$argon2id$")
    assert "aangemaakt" in capsys.readouterr().out


def test_create_user_refuses_a_double_email_and_a_short_password(db_url: str, monkeypatch, capsys) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("test-wachtwoord\ntest-wachtwoord\nkort\n"))
    assert main(["create-user", "a@example.org", "--password-stdin"]) == 0

    assert main(["create-user", "A@example.org", "--password-stdin"]) == 1
    assert "bestaat al" in capsys.readouterr().err
    assert main(["create-user", "b@example.org", "--password-stdin"]) == 1
    assert "minstens 12 tekens" in capsys.readouterr().err
    assert [email for email, _, _ in _users(db_url)] == ["a@example.org"]


def test_seed_test_users_needs_seed_password(db_url: str, capsys) -> None:
    assert main(["seed-test-users"]) == 1
    assert "SEED_PASSWORD" in capsys.readouterr().err


def test_seed_test_users_creates_the_fictional_accounts_once(db_url: str, monkeypatch, capsys) -> None:
    monkeypatch.setenv("SEED_PASSWORD", "test-wachtwoord")

    assert main(["seed-test-users"]) == 0
    assert main(["seed-test-users"]) == 0

    assert [(email, role) for email, role, _ in _users(db_url)] == [
        ("beheerder@example.org", "admin"),
        ("recruiter@example.org", "recruiter"),
    ]
    assert "bestond al" in capsys.readouterr().out
