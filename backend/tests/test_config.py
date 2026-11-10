"""Instellingen: de database-URL en duidelijke Nederlandse meldingen."""

import pytest

from app.core.config import ConfigError, Settings, get_settings


def test_database_url_is_built_from_postgres_settings_with_special_characters() -> None:
    settings = Settings(_env_file=None, database_url=None, postgres_password="x@y:z/w", postgres_host="db.example")

    url = settings.database_url_object()

    assert url.drivername == "postgresql+psycopg"
    assert url.password == "x@y:z/w"
    assert url.host == "db.example"
    assert "x@y:z/w" not in repr(settings)


def test_plain_postgresql_url_gets_the_psycopg_driver() -> None:
    settings = Settings(_env_file=None, database_url="postgresql://sourcing@localhost:5432/sourcing")

    assert settings.database_url_object().drivername == "postgresql+psycopg"


def test_missing_database_settings_give_a_dutch_message(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("DATABASE_URL", "POSTGRES_PASSWORD"):
        monkeypatch.delenv(name, raising=False)
    settings = Settings(_env_file=None)

    with pytest.raises(ConfigError, match="Zet POSTGRES_PASSWORD"):
        settings.database_url_object()


def test_invalid_setting_names_the_variable_but_not_the_value(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POSTGRES_PORT", "geen-getal")

    with pytest.raises(ConfigError, match="POSTGRES_PORT") as error:
        get_settings()

    assert "geen-getal" not in str(error.value)


def test_log_level_may_be_lowercase() -> None:
    assert Settings(_env_file=None, log_level="debug").log_level == "DEBUG"
