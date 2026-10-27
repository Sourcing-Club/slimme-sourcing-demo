# 03 · Fase A: één opzet genereren

Doel: in ongeveer één week een **walking skeleton**. Dat is een app die van begin tot eind draait, maar nog bijna niets doet. Alle schermen en onderdelen bouwen we daarna op dit skelet.

Waarom eerst één opzet? Dan:
- gebruikt iedereen dezelfde mappen, namen, API-vorm en testtools;
- kan de AI in fase B steeds voortbouwen op bestaande voorbeelden (betere output);
- staat de pipeline er al vanaf dag één.

## A1 · Eisen analyseren met AI (DEV 1)

**Wie:** Levi en Issam elk voor hun eigen deel. Joran controleert.

1. Geef de AI AOE H3 (user stories + kwaliteitseisen) en `01-projectcontext.md`. Let op: alleen wat gedeeld mag worden.
2. Prompt **P5 Eisen-analyse** ([06-prompts.md](06-prompts.md)): laat de AI tegenstrijdigheden, gaten en onduidelijke eisen zoeken, en per eis een testbare norm voorstellen.
3. Vergelijk met je eigen analyse. Wat vond de AI wel en jij niet? En andersom? Wat was onzin?
4. Zet echte verbeteringen in AOE H3 en het wijzigingslog. Open vragen → issue of naar Theo/Guido.

**Bewijs:** log + vergelijking AI vs. eigen analyse.

## A2 · 2–3 opzetten laten voorstellen en vergelijken (DEV 2)

**Wie:** Issam (backend/data), Levi (frontend). Joran toetst aan de eisen.

1. Prompt **P6 Opzet-voorstellen**: laat de AI 2 à 3 verschillende opzetten maken **binnen de vaste keuzes** (bijv. mappenstructuur, hoe types tussen backend en frontend gedeeld worden, hoe polling werkt, hoe de AI-aanroep is afgeschermd).
2. Doe dit met **twee verschillende AI-tools of modellen** als dat mag. Zo kun je ook de tools vergelijken (handig voor DEV 6 en AIC 6).
3. Vergelijk in een tabel op de criteria uit AOE §3.2: onderhoudbaar, testbaar, veilig, past bij NL Design System, uitrol ≤ 15 min.
4. Kies samen één opzet. Leg vast in AOE H7 (rij per besluit) en in `01-projectcontext.md`.

**Bewijs:** de vergelijkingstabel + besluit in H7.

## A3 · Skelet genereren (DEV 3, DEV 5)

Na de keuze genereert iedereen zijn eigen deel. Elk deel is een eigen branch en PR.

| Deel | Wie | Branch | Wat erin moet |
|---|---|---|---|
| Backend-skelet | Issam | `setup/backend-skelet` | FastAPI-app met `/api/v1`, `/health`, problem+json-foutafhandeling met `correlationId`, PostgreSQL-koppeling met migraties, één voorbeeld-endpoint (`GET /searches` met lege lijst), pytest met 1 test, OpenAPI zichtbaar op `/docs` |
| Database + Compose | Joran (basis), Issam (backend-deel) | `setup/docker-compose` | `docker-compose.yml` met backend, frontend, postgres, ollama, prometheus, grafana. `.env.example` zonder echte sleutels. Basis staat er; Issam sluit de backend aan (`requirements.txt`, `app/main.py`, `/health`, `/metrics`). **Tijdelijk:** de huidige Docker-/Dokploy-opzet van Joran is een noodoplossing. De officiële uitrol, pipeline en monitoring doen de oorspronkelijke eigenaren (Levi #184 frontend, Issam #155, #173 en #184 backend) |
| Frontend-skelet | Levi | `setup/frontend-skelet` | Next.js + TypeScript, NL Design System ingesteld (tokens, lettertype lokaal), layout met header/footer, TanStack Query-provider, Zustand-store voor gebruiker, API-client met types uit de OpenAPI-spec, MSW met fictieve data, Vitest met 1 test, één lege pagina per scherm (1–8) |
| Gedeelde componenten | Levi | `setup/frontend-skelet` | Knop, formulierveld, tabel, foutmelding, laadstatus, **AI-label** |
| Basis beoordelen | Joran | `setup/beoordelen-basis` | Lege pagina's 4, 5, 6, 7 op het skelet, component `SafeText` (toont externe/AI-tekst altijd als platte tekst) |
| Pipeline | Levi (frontend) + Issam (backend) | `setup/pipeline` | Build, typecheck, lint, tests als kwaliteitspoort; geen merge zonder groen. Platform: zie open punt in projectcontext |

Gebruik prompt **P7 Skelet** en geef daarbij de gekozen opzet uit A2 mee.

### Doelstructuur (pas aan als A2 iets anders kiest)

```
/
├── AGENTS.md, CLAUDE.md, README.md
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── app/
│   │   ├── main.py            FastAPI-app, routers
│   │   ├── api/v1/            searches.py, candidates.py, export.py, auth.py, health.py
│   │   ├── core/              config, security (hashing, sessie), errors (problem+json), logging
│   │   ├── db/                modellen, sessie, migraties
│   │   ├── services/          zoeklogica, matching, opschonen
│   │   ├── ai/                ollama-client, prompts
│   │   └── sources/           orcid.py, linkedin.py (één bestand per bron)
│   └── tests/
├── frontend/
│   ├── app/                   (login), searches, searches/new, searches/[id], .../review, .../candidates/[cid], .../export, admin
│   ├── components/            gedeelde componenten (+ AiLabel, SafeText)
│   ├── features/              per scherm de eigen componenten en hooks
│   ├── lib/                   api-client, query-keys, store (Zustand)
│   ├── mocks/                 MSW-handlers + fictieve data
│   └── tests/                 e2e (Playwright)
├── monitoring/                prometheus.yml, grafana-dashboards
└── docs/                      ai-workflow, ai-log, referentie
```

## A4 · Skelet reviewen: is het "walking"?

Het skelet is klaar als dit allemaal waar is:

- [ ] `docker compose up` start alles zonder handwerk
- [ ] Frontend toont scherm 2 met data uit `GET /api/v1/searches` (leeg is goed)
- [ ] Frontend werkt ook alleen met MSW (zonder backend)
- [ ] `/health` geeft status van database en Ollama
- [ ] Een fout in de backend komt als problem+json met `correlationId` in de frontend
- [ ] Pipeline draait en blokkeert een PR met een falende test
- [ ] Elke persoon heeft minstens één logregel over fase A

Joran loopt de lijst langs met de eisen uit AOE H3 en §3.2 en meldt wat ontbreekt.

## Tijdsindicatie

| Dag | Wat |
|---|---|
| 1 | A1 eisen-analyse (parallel) |
| 2 | A2 voorstellen + keuze in teamoverleg |
| 3–4 | A3 skelet genereren en reviewen |
| 5 | A4 check + PR's mergen + korte demo aan Theo |
