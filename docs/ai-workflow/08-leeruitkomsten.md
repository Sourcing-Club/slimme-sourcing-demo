# 08 · Leeruitkomsten: welke stap levert welk bewijs

De workflow is zo opgezet dat iedereen **eigen** bewijs verzamelt, ook al bouwen we samen. Hieronder per persoon. Het totaaloverzicht per indicator staat in #190 (Joran), #191 (Levi) en #192 (Issam).

Indicatoren die niet in deze workflow zitten (bijv. AD, PJM, POS) staan onderaan bij "buiten deze workflow".

## Joran – FAD, AIC (en AD)

| Indicator | Stap in de workflow | Bewijs | Issue |
|---|---|---|---|
| FAD 1 doelgroep en ontwerp | Kaart scherm 5/6: van interview-inzichten en wireframe naar scherm | Ontwerp → scherm, met bron (AOE §2.2) | #160, #161 |
| FAD 2 bouwen, componenten | Fase A `setup/beoordelen-basis` + kaarten 4, 5, 6, 7 | PR's, componenten `AiLabel`/`SafeText`/beslisknoppen | #154, #159, #160, #161, #163 |
| FAD 3 koppeling backend + state | Kaarten 4, 5 en 7: polling, TanStack Query, `useMutation`, optimistic update, Word-bestand uit API-data | Code + tests met MSW | #159, #160, #163 |
| FAD 4 WCAG + XSS | Review-checklist + testen | axe/Lighthouse-rapport, XSS-test met payload | #172, #174 |
| FAD 5 testen | [05-testen-met-ai.md](05-testen-met-ai.md) | Vitest + Playwright, usability-test | #170, #171, #174 |
| FAD 6 tools en AI doelgericht | **Deze workflow ontwerpen en bijhouden** + eigen log | `docs/ai-workflow/`, `docs/ai-log/joran.md`, PR's die AGENTS.md verbeteren | #188 |
| AIC 2 AI kritisch beoordelen | Testset + matchkwaliteit, review van AI-output op bias | Testset, uitslag matchkwaliteit, bias-analyse | #168, #169 |
| AIC 6 reflectie als AI-consultant | Logs + sprintvragen (07) | Reflectie met voorbeelden uit de logs van het hele team | #180, #188 |

## Levi – FAD, DVO, DEV

| Indicator | Stap in de workflow | Bewijs | Issue |
|---|---|---|---|
| DEV 1 eisen met AI | **A1** eisen-analyse (P5) | Tabel AI vs. eigen analyse, wijzigingen AOE H3 | #188 |
| DEV 2 ontwerp met AI | **A2** opzetten genereren en vergelijken (P6), liefst 2 tools | Vergelijkingstabel + besluit AOE H7 | #188 |
| DEV 3 coderen met AI | **A3** frontend-skelet + kaarten 1, 2, 3, 8 | PR's + logregels per stap | #156–#158, #162 |
| DEV 4 testen met AI | P8 + "maak de code kapot"-controle | Gegenereerde vs. aangepaste tests in log | #171 |
| DEV 5 uitrol en monitoring | Frontend-pipeline in A3 | Pipeline-config, uitroltijd ≤ 15 min | #155 |
| DEV 6 reflectie en advies | Sprintvragen (07) + logs | Reflectie + advies over AI-tools | #180 |
| FAD 1–5 | Kaarten 1, 2, 3, 8 + testen | Zie kaarten | #156–#158, #162, #170–#172 |
| FAD 6 tools | Pipeline, devtools, eigen log | Pipeline + log | #155, #188 |
| DVO 1 kwaliteitscriteria valideren | Normen uit projectcontext §8 toetsen | Usability-test, validatie met Guido | #170 |
| DVO 2–3 teststrategie, security/performance | Testen + review-checklist | Lighthouse, WCAG, security-check | #172, #174 |
| DVO 4 proces verbeteren | **AGENTS.md en prompts bijwerken na fouten** | PR's op workflow + sprintreview | #175, #187 |
| DVO 5 scrum | Cyclus per kaart op het bord | Bord + sprintreviews | #187 |
| DVO 6 tools inrichten | Pipeline, Docker Compose (frontend) | Config + uitleg | #155, #184 |

## Issam – BSD, DVO, DEV

| Indicator | Stap in de workflow | Bewijs | Issue |
|---|---|---|---|
| DEV 1 eisen met AI | **A1** eisen-analyse backend (P5) | Tabel AI vs. eigen analyse | #188 |
| DEV 2 ontwerp met AI | **A2** opzetten backend/data vergelijken (P6) | Vergelijkingstabel + besluit AOE H7 | #188 |
| DEV 3 coderen met AI | **A3** backend-skelet + kaarten API, database, AI/bronnen, export | PR's + logregels | #163, #164, #166, #167 |
| DEV 4 testen met AI | P8 + pytest met nep-Ollama | Gegenereerde vs. aangepaste tests | #171 |
| DEV 5 uitrol en monitoring (incl. modeldrift) | Backend-pipeline + kaart monitoring | Pipeline, Grafana met matchscore | #155, #173 |
| DEV 6 reflectie en advies | Sprintvragen (07) + logs | Reflectie + advies | #180 |
| BSD 1 architectuur | A2-besluit, datamodel | AOE H4/H5/H7 | #153, #165 |
| BSD 2 API en logica | Kaart API en zoeklogica, export-endpoint (data) | Endpoints + pytest + OpenAPI | #163, #164 |
| BSD 3 database en bewaartermijnen | Kaart database | Migraties + opschoontest | #166 |
| BSD 4 koppelingen en beveiliging | Kaarten inloggen (backend) en AI/bronnen | Hashing, sessie, prompt-injectietest | #156, #167 |
| BSD 5 CI/CD en tests | Pipeline met tests als poort | Pipeline-config | #155, #171 |
| BSD 6 monitoring | Kaart monitoring | Dashboard + health | #173 |
| BSD 7 documentatie en overdracht | OpenAPI + beheerplan | `/docs`, overdrachtsdocument | #182, #184 |
| DVO 1–6 | Zelfde als Levi, vanuit de backend | Zie #192 | #152, #155, #169, #172, #175, #187 |

## Buiten deze workflow

- **Joran – AD 1–6, AIC 1, 3, 4, 5:** adviesrapport, context- en marktanalyse, impact- en veranderplan, eindpresentatie (#176–#179, #186). Wél bruikbaar uit de workflow: de logs en de matchkwaliteit als praktijkvoorbeeld van AI-inzet en de risico's daarvan.
- **Iedereen – PJM:** bord, sprintreviews, acceptatietest (#185, #187). De cyclus per kaart maakt het bord vanzelf een goed bewijs.
- **Iedereen – POS:** nog geen taak (#189). Idee: het ethische dilemma "mag de PoC LinkedIn gebruiken?" of "hoeveel laten we de AI beslissen?" komt vanzelf uit deze workflow.
