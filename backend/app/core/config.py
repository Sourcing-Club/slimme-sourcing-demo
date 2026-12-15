"""Instellingen van de backend.

Alles komt uit omgevingsvariabelen of een `.env`-bestand, nooit uit de code (BIO: geen geheimen in code of images).
Volgorde: eerst `.env` in de hoofdmap van de repo (dezelfde als voor Docker Compose), daarna `backend/.env`.
Echte omgevingsvariabelen gaan altijd voor.
"""

from pathlib import Path
from typing import Annotated, Literal

from pydantic import AliasChoices, Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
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
        validate_by_name=True,  # in code en tests mag de veldnaam, ook als de omgevingsvariabele anders heet
    )

    # Database: een volledige DATABASE_URL, of de losse POSTGRES_*-waarden (dezelfde als in Docker Compose).
    database_url: SecretStr | None = None
    postgres_user: str = "sourcing"
    postgres_password: SecretStr | None = None
    postgres_db: str = "sourcing"
    postgres_host: str = "localhost"
    postgres_port: int = Field(default=5432, ge=1, le=65535)

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # Bronnen die aan staan, met komma's (bijv. ENABLED_SOURCES=linkedin-xray,orcid). Zie app/sources/.
    enabled_sources: Annotated[list[str], NoDecode] = ["linkedin-xray"]

    # LinkedIn X-ray: zoekmachines in volgorde van voorkeur. Brave en Serper (Amerikaanse diensten) pas
    # toevoegen na akkoord van de privacy officer (#165).
    xray_providers: Annotated[list[Literal["searxng", "brave", "serper"]], NoDecode] = ["searxng"]
    searxng_url: str | None = None
    searxng_engines: str = "duckduckgo,bing"
    brave_api_key: SecretStr | None = None
    serper_api_key: SecretStr | None = None

    # Exa (AI-zoekmachine, Amerikaanse dienst): staat pas aan als 'exa' in ENABLED_SOURCES staat (#165).
    # EXA_KEY of EXA_API_KEY, net als in exa_zoeken.py.
    exa_key: SecretStr | None = Field(default=None, validation_alias=AliasChoices("EXA_KEY", "EXA_API_KEY"))

    # ORCID (open register van onderzoekers): staat aan als 'orcid' in ENABLED_SOURCES staat. Werkt zonder client
    # (anoniem, max. 25.000 verzoeken per dag). Met een gratis "public API client" van orcid.org: 100.000 per dag.
    orcid_client_id: str | None = None
    orcid_client_secret: SecretStr | None = None

    # Cache van bronantwoorden in dagen (0 = uit). Er staan persoonsgegevens in, dus nooit langer dan de
    # bewaartermijn van kandidaten (28 dagen).
    cache_ttl_days: int = Field(default=7, ge=0, le=28)
    # Na een blokkade (bijv. te veel verzoeken) blijft een zoekdienst zo lang dicht.
    source_cooldown_minutes: int = Field(default=15, ge=1, le=24 * 60)
    # Zo lang mag één bron over een zoekopdracht doen. Een hele zoekopdracht hoort binnen 5 minuten klaar te zijn.
    source_timeout_seconds: int = Field(default=240, ge=10, le=600)
    # Zoveel zoekopdrachten mag één gebruiker per uur starten. Met Exa aan kost elke zoekopdracht tegoed.
    searches_per_hour: int = Field(default=20, ge=1, le=500)

    # Taalmodel via Open WebUI (#167, app/ai/openwebui.py). Staat uit: het zoekprofiel komt dan uit vaste regels
    # (services/vacancy.py). Open WebUI draait op een eigen server in de EU; er gaat niets naar een externe AI-dienst.
    ai_enabled: bool = False
    # Adres van Open WebUI, zonder /api (bijv. 'https://openwebui.example.nl').
    openwebui_url: str | None = None
    # API-sleutel uit Open WebUI (Instellingen → Account → API-sleutels). Alleen in .env, nooit in code of log.
    openwebui_api_key: SecretStr | None = None
    # Het model zoals Open WebUI het noemt (id uit /api/models). Zie docs/referentie/modelkeuze-taalmodel.md.
    openwebui_model: str | None = None
    # Zo lang mag het model over één vacature doen. Op een server zonder videokaart kan dat ruim een minuut zijn.
    ai_timeout_seconds: int = Field(default=180, ge=10, le=600)
    # Zo lang mag het beoordelen van alle kandidaten van één zoekopdracht duren (services/matching.py). Daarna is de
    # zoekopdracht toch klaar, met kandidaten zonder beoordeling. Met de bronnen samen binnen 5 minuten.
    matching_timeout_seconds: int = Field(default=60, ge=1, le=600)
    # Kev: het lokale beslismodel dat kandidaten op de eisen beoordeelt (app/ai/kev.py). Leeg: de matching staat uit.
    kev_url: str | None = None
    # Dezelfde sleutel als de Kev-container krijgt (KEV_API_KEY). Alleen in .env.
    kev_api_key: SecretStr | None = None
    # Welk Kev-model draait, bijv. 'kev-0.8b' of 'kev-4b'. Komt bij de zoekopdracht en op scherm 8 (modelVersion).
    kev_model: str = Field(default="kev-0.8b", min_length=1, max_length=100)

    # Bewaartermijnen (AOE §5.2; nog af te stemmen met de privacy officer, #165). Een afgewezen kandidaat wordt
    # direct verwijderd; de rest ruimt de backend elk uur op.
    retention_search_days: int = Field(default=30, ge=1, le=30)
    retention_candidate_days: int = Field(default=28, ge=1, le=28)
    # Foutenlog en exportlog (scherm 8). Zonder kandidaatgegevens, maar het exportlog bevat wel e-mailadressen van
    # medewerkers. Een half jaar is een aanname: de termijn vragen we aan de privacy officer (#165).
    retention_log_days: int = Field(default=180, ge=1, le=730)

    # Inloggen (#156). Een sessie duurt max. 8 uur (AOE §5.2).
    session_max_hours: int = Field(default=8, ge=1, le=8)
    # Cookie alleen via https. Browsers zien localhost ook als veilig, dus lokaal kan dit aan blijven.
    session_cookie_secure: bool = True
    # Waar de app draait: alleen die herkomst (Origin) mag een POST, PUT, PATCH of DELETE doen (CSRF).
    allowed_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000", "http://localhost:8000"]
    # Rem op inlogpogingen: zoveel mislukte pogingen per e-mailadres binnen het venster, daarna 429.
    login_max_attempts: int = Field(default=5, ge=1, le=100)
    login_window_minutes: int = Field(default=15, ge=1, le=24 * 60)
    # Wachtwoord voor de verzonnen testaccounts (python -m app.cli seed-test-users). Alleen lokaal.
    seed_password: SecretStr | None = None

    @field_validator("log_level", mode="before")
    @classmethod
    def _log_level_upper(cls, value: object) -> object:
        return value.upper() if isinstance(value, str) else value

    @field_validator("enabled_sources", "xray_providers", "allowed_origins", mode="before")
    @classmethod
    def _comma_separated(cls, value: object) -> object:
        # In .env staat een lijst als tekst met komma's: 'searxng,brave'.
        if isinstance(value, str):
            return [part.strip().lower().rstrip("/") for part in value.split(",") if part.strip()]
        return value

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
