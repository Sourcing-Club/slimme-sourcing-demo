# Backend – Slimme Sourcing

Python + FastAPI + PostgreSQL. De backend zoekt openbare kandidaatprofielen in meerdere bronnen, voegt ze samen en
levert ze aan de frontend. Hij geeft **geen geschiktheidsscores**: de recruiter beslist.
Plan en stappen: [docs/plannen/issam-zoekbackend.md](../docs/plannen/issam-zoekbackend.md).

Dit is stap 1 (het skelet): `/health`, `GET /api/v1/searches` (nog een lege lijst), foutafhandeling, logging,
PostgreSQL met migraties, Docker Compose en de pipeline. De bronnen komen in de volgende stappen.

## Starten met Docker Compose

Vanuit de hoofdmap van de repo:

```bash
cp .env.example .env          # vul POSTGRES_PASSWORD en SEARXNG_SECRET in
docker compose up -d --build
```

| Dienst | Adres (alleen op je eigen computer) |
|---|---|
| Backend, OpenAPI | http://localhost:8000/docs |
| Status | http://localhost:8000/health |
| PostgreSQL | localhost:5432 |
| SearXNG | http://localhost:8888 |

Draait er al een andere SearXNG op poort 8888? Stop die, of zet `SEARXNG_HOST_PORT` in `.env` op een andere poort.

## Starten zonder Docker (ontwikkelen)

Nodig: Python 3.13 en een PostgreSQL (bijv. alleen die uit Docker Compose: `docker compose up -d postgres`).

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:create_app --factory --reload
```

De backend leest `.env` in de hoofdmap (dezelfde als Docker Compose) en daarna `backend/.env`.

## Testen en controleren

```bash
cd backend
ruff check . && ruff format --check .     # lint en opmaak
pytest                                    # tests
pip-audit -r requirements.txt             # bekende kwetsbaarheden
```

Tests met het label `db` hebben een echte PostgreSQL nodig. Zonder `TEST_DATABASE_URL` worden ze overgeslagen; in de
pipeline draaien ze altijd. Lokaal met de database uit Docker Compose, in een aparte testdatabase:

```bash
docker compose exec postgres createdb -U sourcing sourcing_test     # eenmalig
TEST_DATABASE_URL=postgresql+psycopg://sourcing:<wachtwoord>@localhost:5432/sourcing_test pytest
```

## Mappen

| Map | Wat erin staat |
|---|---|
| `app/main.py` | De app: `create_app()` zet alles in elkaar |
| `app/api/` | Endpoints. `health.py` (`/health`), `v1/` (alles onder `/api/v1`) |
| `app/core/` | Instellingen (`config.py`), fouten (`errors.py`), logging (`logging.py`), correlationId (`middleware.py`) |
| `app/db/` | Databaseverbinding, modellen en Alembic-migraties |
| `app/schemas/` | Wat de API in- en uitgaat (Pydantic, JSON in camelCase) |
| `tests/` | pytest, alleen met verzonnen gegevens |

## Afspraken

- **Namen** in de code in het Engels, commentaar en meldingen in het Nederlands (B1).
- **API** onder `/api/v1`, JSON in camelCase. Een nieuw endpoint maakt zijn router met `api_router()` uit
  `app/api/routing.py` en komt in de lijst in `app/api/v1/__init__.py`.
- **Fouten** zijn `application/problem+json` met een Nederlandse `title` en een `correlationId`. Gooi `AppError`
  voor een verwachte fout. Een onverwachte fout wordt een nette 500 zonder details.
- **Logs** zijn JSON met een `correlationId`, en bevatten nooit persoonsgegevens. Log vaste velden via
  `logger.info("...", extra={"fields": {...}})`: geen namen, profiellinks of zoektekst, ook niet in de logtekst.
  De tekst van een fout komt niet in de log, alleen het soort fout.
- **Geheimen** alleen in `.env` (staat in `.gitignore`), nooit in de code of het Docker-image.
- **Eén proces:** de backend draait als één uvicorn-proces, zodat de limiet per externe dienst gedeeld wordt.
