"""Gebruikers beheren vanaf de opdrachtregel (er is geen registratiescherm).

Vanuit backend/, of in Docker met `docker compose exec backend python -m app.cli ...`:

    python -m app.cli create-user naam@voorbeeld.nl --role admin    vraagt om het wachtwoord
    python -m app.cli seed-test-users                               alleen lokaal: de verzonnen testaccounts
"""

import argparse
import asyncio
import getpass
import sys

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import ConfigError, Settings, get_settings
from app.core.security import hash_password
from app.db.models import User
from app.db.session import build_engine, build_session_factory
from app.services.auth import normalize_email

MIN_PASSWORD_LENGTH = 12
# Dezelfde verzonnen accounts als de nep-backend van de frontend (frontend/mocks/data.ts).
TEST_USERS = (("recruiter@example.org", "recruiter"), ("beheerder@example.org", "admin"))


async def create_user(session_factory: async_sessionmaker[AsyncSession], email: str, password: str, role: str) -> bool:
    """Maakt de gebruiker aan. False als het e-mailadres al bestaat."""
    async with session_factory() as db:
        if await db.scalar(select(User).where(User.email == normalize_email(email))) is not None:
            return False
        db.add(User(email=normalize_email(email), password_hash=hash_password(password), role=role, is_active=True))
        await db.commit()
        return True


async def _run(args: argparse.Namespace, settings: Settings, password: str | None) -> int:
    engine = build_engine(settings)
    session_factory = build_session_factory(engine)
    try:
        if args.command == "create-user":
            if not await create_user(session_factory, args.email, password or "", args.role):
                print(f"Er bestaat al een gebruiker met {args.email}.", file=sys.stderr)
                return 1
            print(f"Gebruiker {args.email} ({args.role}) aangemaakt.")
            return 0
        for email, role in TEST_USERS:
            created = await create_user(session_factory, email, password or "", role)
            print(f"{email} ({role}): {'aangemaakt' if created else 'bestond al'}")
        return 0
    finally:
        await engine.dispose()


def _read_password(from_stdin: bool) -> str | None:
    if from_stdin:
        return sys.stdin.readline().rstrip("\n")
    password = getpass.getpass("Wachtwoord: ")
    if getpass.getpass("Nog een keer: ") != password:
        print("De wachtwoorden zijn niet gelijk.", file=sys.stderr)
        return None
    return password


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description="Gebruikers beheren voor Slimme Sourcing.")
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create-user", help="nieuwe gebruiker; vraagt om het wachtwoord")
    create.add_argument("email")
    create.add_argument("--role", choices=["recruiter", "admin"], default="recruiter")
    create.add_argument("--password-stdin", action="store_true", help="wachtwoord lezen van stdin (voor scripts)")
    commands.add_parser(
        "seed-test-users", help="verzonnen testaccounts (alleen lokaal); het wachtwoord komt uit SEED_PASSWORD"
    )
    args = parser.parse_args(argv)

    try:
        settings = get_settings()
    except ConfigError as exc:
        print(exc, file=sys.stderr)
        return 1

    if args.command == "create-user":
        password = _read_password(args.password_stdin)
        if password is None:
            return 1
        if len(password) < MIN_PASSWORD_LENGTH:
            print(f"Kies een wachtwoord van minstens {MIN_PASSWORD_LENGTH} tekens.", file=sys.stderr)
            return 1
    else:
        if settings.seed_password is None:
            print("Zet SEED_PASSWORD in .env (alleen lokaal, voor de verzonnen testaccounts).", file=sys.stderr)
            return 1
        password = settings.seed_password.get_secret_value()
    return asyncio.run(_run(args, settings, password))


if __name__ == "__main__":
    sys.exit(main())
