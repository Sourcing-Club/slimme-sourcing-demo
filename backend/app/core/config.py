"""Instellingen van de backend.

Alles komt uit omgevingsvariabelen of een `.env`-bestand, nooit uit de code (BIO: geen geheimen in code of images).
Volgorde: eerst `.env` in de hoofdmap van de repo (dezelfde als voor Docker Compose), daarna `backend/.env`.
Echte omgevingsvariabelen gaan altijd voor.
"""

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

BACKEND_DIR = Path(__file__).resolve().parents[2]
ENV_FILES = (BACKEND_DIR.parent / ".env", BACKEND_DIR / ".env")

# SQLAlchemy-driver voor PostgreSQL met psycopg 3 (werkt synchroon en async).
DB_DRIVER = "postgresql+psycopg"


class ConfigError(RuntimeError):
    """Een instelling ontbreekt of klopt niet. De melding is bedoeld voor wie de backend start."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILES,
        env_file_encoding="utf-8",
        env_ignore_empty=True,  # een lege waarde in .env telt als "niet ingevuld"
        extra="ignore",
    )

    # Database: een volledige DATABASE_URL, of de losse POSTGRES_*-waarden (dezelfde als in Docker Compose).
    database_url: SecretStr | None = None
    postgres_user: str = "sourcing"
    postgres_password: SecretStr | None = None
    postgres_db: str = "sourcing"
    postgres_host: str = "localhost"
    postgres_port: int = Field(default=5432, ge=1, le=65535)

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @field_validator("log_level", mode="before")
    @classmethod
    def _log_level_upper(cls, value: object) -> object:
        return value.upper() if isinstance(value, str) else value

    def database_url_object(self) -> URL:
        """De database-URL voor SQLAlchemy. Het wachtwoord komt zo niet in logs of foutmeldingen."""
        if self.database_url is not None:
            try:
                url = make_url(self.database_url.get_secret_value())
            except ArgumentError:
                raise ConfigError("DATABASE_URL is geen geldige database-URL. Zie .env.example.") from None
            # Met 'postgresql://' kiest SQLAlchemy psycopg2; wij gebruiken psycopg 3.
            if url.drivername in ("postgres", "postgresql"):
                url = url.set(drivername=DB_DRIVER)
            return url
        if self.postgres_password is None:
            raise ConfigError(
                "Geen database ingesteld. Zet POSTGRES_PASSWORD of DATABASE_URL in .env (zie .env.example)."
            )
        return URL.create(
            drivername=DB_DRIVER,
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


def get_settings() -> Settings:
    """Leest de instellingen. Klopt er iets niet, dan noemt de melding de naam van de instelling (niet de waarde)."""
    try:
        return Settings()
    except ValidationError as exc:
        names = sorted({str(error["loc"][0]).upper() for error in exc.errors() if error["loc"]})
        raise ConfigError(f"Deze instellingen kloppen niet: {', '.join(names)}. Zie .env.example.") from None
