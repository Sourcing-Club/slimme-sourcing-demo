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

```bash
cp .env.example .env      # vul de wachtwoorden en SESSION_SECRET in
docker compose up -d --build
```

| Dienst | Adres |
|---|---|
| Frontend | http://localhost:3000 |
| Backend (OpenAPI op `/docs`) | http://localhost:8000 |
| Grafana | http://localhost:3001 |
| Prometheus | http://localhost:9090 |
| Ollama | http://localhost:11434 |

Alles staat alleen op `127.0.0.1` open. Een GPU voor Ollama: `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d`.
De backend start pas als `backend/requirements.txt` en `backend/app/main.py` er zijn (backend-skelet, Issam).

## Online (Dokploy)

De PoC draait op de Dokploy-server van Joran, project **Slimme Sourcing (NVWA PoC)**. Alleen fictieve data.

> **Let op: tijdelijk.** Deze Dokploy-opzet is een tijdelijke oplossing, zodat we nu al een online versie hebben. De officiële uitrol, pipeline en monitoring worden gedaan door de oorspronkelijke eigenaren van de issues: Levi (frontend uitrollen, #184), Issam (backend-pipeline #155, monitoring en health #173, backend uitrollen #184).

| Onderdeel | Hoe | Bron |
|---|---|---|
| frontend | Dockerfile uit `frontend/`, rolt uit bij push naar `prototype/iteration-2` (alleen bij wijzigingen in `frontend/`) | `https://sourcing.joranit.com` |
| backend | Dockerfile uit `backend/`, idem voor `backend/` | `https://sourcing.joranit.com/api` |
| database | PostgreSQL 17 van Dokploy, niet van buitenaf bereikbaar | – |
| ollama | image `ollama/ollama`, alleen intern | – |

Wachtwoorden en `SESSION_SECRET` staan alleen in Dokploy, niet in de repo.
Prometheus en Grafana draaien (nog) niet online; lokaal wel via `docker compose`.
## Pipeline

Bij elke pull request draait [GitHub Actions](.github/workflows/frontend.yml) voor de frontend: lint, typecheck, tests, `npm audit` (geen high/critical) en build.
Geen merge zonder review en groene build: zet in GitHub bij **Settings → Branches** een regel op `prototype/iteration-2`, `develop` en `main` met *Require a pull request* (1 approval) en de required check *Lint, typecheck, test en build*.
