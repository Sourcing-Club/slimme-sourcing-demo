# Slimme Sourcing – iteratie 2

Proof of concept voor het NVWA Innovatielab: HR-medewerkers vinden zelf kandidaten in Europa voor moeilijk te vullen vacatures. De AI stelt voor, de recruiter beslist.

**Status:** iteratie 2 begint vanaf nul. Eerst bouwen we met AI één opzet (het skelet), daarna per scherm en onderdeel.

- Werkwijze met AI: [docs/ai-workflow/README.md](docs/ai-workflow/README.md)
- Context en vaste keuzes: [docs/ai-workflow/01-projectcontext.md](docs/ai-workflow/01-projectcontext.md)
- Regels voor AI-assistenten: [AGENTS.md](AGENTS.md)
- AI-gebruikslog: [docs/ai-log/](docs/ai-log/)
- De oude demo (iteratie 1): branch `prototype/iteration-1`

Team: Joran Floor, Levi Janssen, Issam Amarnis · Praktijkbegeleider: Theo Budding (NVWA) · Studentbegeleider: Simeon Folkertsma (CHE)

## Lokaal draaien

De hele app (frontend, backend, PostgreSQL, SearXNG en Kev) met Docker Compose:

```bash
cp .env.example .env      # vul POSTGRES_PASSWORD en SEARXNG_SECRET in
docker compose up -d --build
```

De app draait dan op http://localhost:3000, de backend op http://localhost:8000 (OpenAPI op `/docs`).
De eerste keer duurt lang: Kev (beoordeelt kandidaten) bouwt een groot image en downloadt zijn model. Zonder Kev:
zet `KEV_URL=` (leeg) in `.env` en start `docker compose up -d --build postgres searxng backend frontend`.
De frontend stuurt `/api/v1` door naar de backend ([frontend/proxy.ts](frontend/proxy.ts)). Meer in [backend/README.md](backend/README.md).
Nog niet in Docker Compose: Prometheus en Grafana (#173, Issam).

Aan de frontend werken (direct herladen bij een wijziging): start alleen de backend in Docker, en de frontend met npm.

```bash
docker compose up -d backend
cd frontend
npm install
npm run dev               # http://localhost:3000, /api/v1 gaat naar http://localhost:8000
```

## Pipeline

Bij elke pull request draait GitHub Actions:

- [Frontend](.github/workflows/frontend.yml): lint, typecheck, tests, `npm audit` (geen high/critical) en build.
- [Backend](.github/workflows/backend.yml): ruff, pytest (met een echte PostgreSQL), `pip-audit`, controle van `docker-compose.yml` en de Docker-build. Plus gitleaks op gelekte geheimen in de hele repo.

Een push op de branch `ACC` (acceptatie) rolt [Uitrol Azure](.github/workflows/azure-dev.yml) de app met de Azure Developer CLI (`azd`) uit naar Azure Container Apps (West Europe). Eenmalige stappen: [docs/azure-uitrol.md](docs/azure-uitrol.md).

Geen merge zonder review en groene build: zet in GitHub bij **Settings → Branches** een regel op `prototype/iteration-2`, `develop` en `main` met *Require a pull request* (1 approval) en de required checks *Lint, typecheck, test en build*, *Backend lint, test, audit en build* en *Geheimen (gitleaks)*.
