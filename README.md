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

Frontend:

```bash
cd frontend
npm install
npm run dev               # http://localhost:3000
```

Backend met PostgreSQL en SearXNG (Docker Compose):

```bash
cp .env.example .env      # vul POSTGRES_PASSWORD en SEARXNG_SECRET in
docker compose up -d --build
```

De backend draait dan op http://localhost:8000 (OpenAPI op `/docs`). Meer in [backend/README.md](backend/README.md).
Nog niet in Docker Compose: de frontend en de uitrol (#184, Levi en Issam), en Prometheus en Grafana (#173, Issam).

## Pipeline

Bij elke pull request draait GitHub Actions:

- [Frontend](.github/workflows/frontend.yml): lint, typecheck, tests, `npm audit` (geen high/critical) en build.
- [Backend](.github/workflows/backend.yml): ruff, pytest (met een echte PostgreSQL), `pip-audit`, controle van `docker-compose.yml` en de Docker-build. Plus gitleaks op gelekte geheimen in de hele repo.

Geen merge zonder review en groene build: zet in GitHub bij **Settings → Branches** een regel op `prototype/iteration-2`, `develop` en `main` met *Require a pull request* (1 approval) en de required checks *Lint, typecheck, test en build*, *Backend lint, test, audit en build* en *Geheimen (gitleaks)*.
