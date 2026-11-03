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
cd frontend
npm install
npm run dev               # http://localhost:3000
```

Docker Compose, uitrol en monitoring worden nog opgezet door de eigenaren van de issues: Issam (backend-pipeline #155, monitoring en health #173) en Levi en Issam (deployment #184).

## Pipeline

Bij elke pull request draait [GitHub Actions](.github/workflows/frontend.yml) voor de frontend: lint, typecheck, tests, `npm audit` (geen high/critical) en build.
Geen merge zonder review en groene build: zet in GitHub bij **Settings → Branches** een regel op `prototype/iteration-2`, `develop` en `main` met *Require a pull request* (1 approval) en de required check *Lint, typecheck, test en build*.
