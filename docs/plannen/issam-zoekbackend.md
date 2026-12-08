# Plan Issam · zoekbackend (#164, #166, #167, #173)

Stap 2 van de werkwijze (prompt P1): eerst het plan, daarna pas code. **Goedgekeurd door Issam op 06-11-2026.**
Bron: de opdracht "kandidaten-zoekbackend", de losse scrapers van Issam (buiten de repo), de featurekaarten `backend-*`,
`monitoring-health` en `scherm-1` t/m `scherm-8`, en de AOE v1.7.

## 0. Wat er al ligt

- **Losse Python-scrapers** (niet in de repo, wel getest): LinkedIn X-ray via een zoekmachine (eigen SearXNG, Serper of
  Brave), Exa (zoeken in gewone taal), ORCID, GitHub, en een bulkscript dat bronnen samenvoegt en ontdubbelt. Die
  scrapers zijn het voorbeeld voor zoekopties, verwerking en velden. Exa, Serper en Brave zijn nog niet live getest.
- **Frontend:** inloggen (scherm 1) is gemerged. Scherm 2, 3 en 5 staan op open branches. Alle types zijn een
  aanname tot de OpenAPI-spec van de backend er is.
- **Backend:** nog niets op deze branch (iteratie 2 begint vanaf nul).

## 1. Besluiten

| # | Onderwerp | Besluit | Status |
|---|---|---|---|
| 1 | Scoring | **Vervallen op 02-12-2026:** de backend beoordeelt kandidaten op de eisen (matching, `docs/backend-contract.md` 11 en 14). Oud: de zoekbackend zoekt en verzamelt. Hij geeft **geen geschiktheidsscore** (AI-verordening: hoog risico). De AI-velden `score`, `explanation`, `summary`, `requirements` en `mailDraft` blijven leeg (`null`); op scherm 8 ook `averageScore` en `modelVersion`, en `/api/v1/health` heeft geen check `ai-model`. Eventuele AI komt apart (#167) | Overgenomen door Issam (10-11-2026); voorgelegd aan Levi en Joran in `docs/backend-contract.md` |
| 2 | Taal | Namen in de code in het Engels (AGENTS.md §5). Commentaar en alle meldingen in het Nederlands | Volgt AGENTS.md |
| 3 | Bronnen | LinkedIn X-ray (SearXNG, Serper, Brave), Exa, ORCID, GitHub. Elke bron is apart aan of uit te zetten. Exa, Serper en Brave staan standaard **uit** tot de privacy officer akkoord geeft | Open punt #165 |
| 4 | Inloggen | Zoals frontend en AOE aannemen: Argon2id, sessietabel, cookie `HttpOnly` + `Secure` + `SameSite=Lax` (eis van Levi), `Path=/`, max. 8 uur, rollen recruiter en beheerder, rem op inlogpogingen (429), testaccounts via `python -m app.cli seed-test-users`. CSRF: herkomstcontrole (`Origin`) op elke POST, PUT, PATCH en DELETE, want `POST /searches` is geen JSON (bestand) | Gebouwd (stap 4) |
| 8 | Zoektermen bij `POST /searches` | Scherm 3 stuurt alleen vacature, regio en methoden. Voorlopig wordt de vacaturetitel de functietitel (zoals `kandidaten_bulk.py`); later kunnen optionele velden op scherm 3 komen. Eerst alleen vacaturetekst; bestand en link later | Vervangen door besluit 9 |
| 9 | Zoeken op een hele vacature | Tekst of bestand (pdf, docx); link later. Zoekprofiel (functie, eisen, opleiding, certificaten): stap 1 met regels, stap 2 met een lokaal taalmodel (Ollama, regels als terugval), stap 3 laat de recruiter het profiel controleren op scherm 3 (featurekaart scherm 3) | Akkoord Issam (13-11-2026); stap 1 en 2 gebouwd. **Gewijzigd 08-12-2026:** geen regels meer, alleen het taalmodel (zonder model: fout); link alleen van werkenvoornederland.nl; profiel = zoektermen (de beste eerst) + eisen; `POST /searches` alleen met het gecontroleerde profiel |
| 5 | Database | PostgreSQL 17 met SQLAlchemy 2 en Alembic (psycopg 3). Tests draaien tegen een echte PostgreSQL (in CI als service) | Volgt AOE §4.3 |
| 6 | CD en hosting | Nog open. CD pas na een besluit over de hosting | Open |
| 7 | AVG-grondslag | Nog af te stemmen met de functionaris gegevensbescherming | Open |

## 2. API-contract

Alles onder `/api/v1` (behalve `/health`), JSON in camelCase, fouten als `application/problem+json` met `correlationId`.
De `title` van een fout is Nederlands (B1) en gaat letterlijk naar de gebruiker.

| Route | Scherm | Stap | Opmerking |
|---|---|---|---|
| `GET /health` | 8 | 1 | Open (zonder sessie). App en database; bronnen vanaf stap 2 |
| `GET /api/v1/searches` | 2 | 1 (lege lijst), 5 | Alleen de eigen zoekopdrachten |
| `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me` | 1 | 4 | Zoals de frontend aanneemt |
| `GET /api/v1/search-methods` | 3 | 2 | Per bron ook de opties (dezelfde als in het script) en of de bron beschikbaar is |
| `POST /api/v1/vacancies/analyses`, `GET /api/v1/vacancies/analyses/{id}` | 3 | 5 | Zoekprofiel (zoektermen en eisen) uit tekst, bestand of werkenvoornederland-link, met het taalmodel; 202 en pollen (besluit 9) |
| `POST /api/v1/searches` | 3 | 5 | `202` + id. Met het gecontroleerde zoekprofiel (`criteria`); de bronnen zoeken op de zoektermen (besluit 9) |
| `GET /api/v1/searches/{id}` | 4 | 5 | `202` zolang de zoekopdracht loopt. Status per bron, met een Nederlandse melding bij een fout |
| `GET /api/v1/searches/{id}/candidates`, `GET /api/v1/candidates/{id}` | 5, 6 | 5 | AI-velden leeg (besluit 1). Extra: `location` en `details[]` (overige scriptvelden) |
| `PATCH /api/v1/candidates/{id}` | 5 | 5 | Besluit of mail. Een afgewezen kandidaat wordt direct verwijderd |
| `GET /api/v1/searches/{id}/export` | 7 | 5 | JSON met alleen goedgekeurde kandidaten (het Word-bestand maakt de frontend) |
| `GET /api/v1/searches/{id}/export.csv` | – | 5 | Nieuw: `;`, UTF-8 met BOM (opent goed in Excel), alleen goedgekeurde kandidaten, formules onschadelijk gemaakt |
| `GET /api/v1/admin/model-quality`, `/admin/errors`, `/admin/exports` | 8 | 5 | Alleen beheerder: besluiten per week, foutenlog en exportlog (contract endpoint 8–10) |
| `GET /api/v1/admin/sources` | 8 | 7 | Nieuw, alleen beheerder: laatste succes, foutpercentage, kosten deze maand, tegoed |

Afwijking van de ERD (AOE §5.3): een kandidaat kan uit meerdere bronnen komen (nodig voor ontdubbelen), dus kandidaat ↔
bron wordt veel-op-veel.

## 3. Opzet

```
backend/app/
  api/v1/     auth, searches, candidates, search_methods, export, admin
  sources/    base.py (interface + register), linkedin_xray.py (searxng | serper | brave), exa.py, orcid.py, github.py
  services/   search_runner, merge, cache, rate_limit, retention, alerts, smoke_test, csv_export
  core/       config (.env), logging (JSON), errors (problem+json), middleware (correlationId)
  db/         SQLAlchemy-modellen en Alembic-migraties
backend/tests/   pytest; per bron verzonnen voorbeeldantwoorden (echte vorm, verzonnen namen, links op .example)
```

- **Bron = plug-in.** Eén klasse per bron met een Pydantic-model voor precies de opties van het script (zelfde
  standaardwaarden), `is_configured()` en `async search()`. Een nieuwe bron (Tavily, Linkup) = één bestand + een test.
- **Uitvoeren.** `POST /searches` geeft `202`. Daarna draaien alle bronnen tegelijk, elk met een eigen time-out. Een bron
  die faalt krijgt `failed` en een Nederlandse melding (sleutel ontbreekt, tegoed op, niet bereikbaar, tijdelijk
  geblokkeerd); de rest gaat door. Zoekvarianten (functies × regio's) krijgen een plafond, zodat een zoekopdracht binnen
  5 minuten klaar is.
- **Ontdubbelen** met de regels van het bulkscript: sleutel = profiel-URL (LinkedIn-slug, ORCID-id, GitHub-login), nooit
  de naam. Lege velden aanvullen; bij fragment, opleiding en eerdere functies wint de langste tekst.
- **Gedeelde limiet per externe dienst** voor alle gebruikers samen: het tempo uit de scripts, wachten bij `429` /
  `Retry-After`, en na een blokkade gaat de bron een tijdje uit. Dit werkt binnen één backendproces (genoeg voor lokale
  hosting); bij meer processen gaat de limiet naar de database.
- **Cache** in PostgreSQL (bron + query + opties), gedeeld tussen gebruikers, met een instelbare bewaartijd. Er staan
  persoonsgegevens in, dus de cache valt ook onder het opruimen.
- **Bewaren:** zoekopdracht 30 dagen, kandidaten 28 dagen, afgewezen kandidaten direct weg (instelbaar). Een dagelijkse
  taak ruimt op en logt alleen aantallen.
- **Monitoring, licht.** JSON-logs per zoekopdracht en per bron (status, duur, aantal, kosten, cache) met
  `correlationId`, zonder namen, links of zoektekst. Een auditlog van wie wat zocht en exporteerde, zonder
  kandidaatgegevens. Waarschuwing via Teams-webhook of e-mail als een bron faalt, het tegoed bijna op is of een bron
  opeens niets meer teruggeeft. Prometheus en Grafana later (#173).
- **CI** (GitHub Actions): ruff, pytest zonder netwerk en zonder sleutels, gitleaks, pip-audit en een Docker-build.

## 4. Stappen

Elke stap is een eigen branch en PR naar `prototype/iteration-2`, met tests.

| # | Wat | Branch |
|---|---|---|
| 1 | Skelet: config, problem+json, correlationId, JSON-logging, `/health`, PostgreSQL + Alembic, `GET /searches` (leeg), Docker Compose met PostgreSQL en SearXNG, CI | `setup/backend-skelet` |
| 2 | Bron-interface + LinkedIn X-ray via SearXNG (daarna Serper en Brave), limiter, cache, `GET /search-methods` | `feat/167-linkedin-xray` |
| 3 | Exa (eerst de actuele API-documentatie nalopen) | `feat/167-exa` |
| 4 | Inloggen | `feat/156-backend-login` |
| 5 | Zoekopdracht-API, ontdubbelen, besluiten, export (JSON en CSV), opruimen, auditlog | `feat/164-zoekopdrachten` |
| 6 | ORCID en GitHub | `feat/167-orcid-github` |
| 7 | Bronstatus, waarschuwingen, nachtelijke rooktest; CD na besluit 6 | `feat/173-monitoring` |

Later: import van de CSV uit de LinkedIn-bladwijzer, Tavily en Linkup.

**Stand 06-11-2026:** stap 1, 2 en 3 zijn gebouwd. Exa is gecontroleerd met docs.exa.ai: de werkwijze van
`exa_zoeken.py` klopt (`category: "people"`, `entities` met werkervaring en opleiding, `costDollars`). Wel anders:
403 = functie uit of team geblokkeerd, 402 = tegoed of budget op, en bij 503 opnieuw proberen. Exa is niet live
getest: hij staat uit tot #165, en een test kost tegoed.

**Stand 10-11-2026:** de frontend van scherm 1, 2, 3 en 8 is klaar; het contract staat in `docs/backend-contract.md`.
Stap 4 (inloggen en rechten, plus `GET /api/v1/health` voor de beheerder) is gebouwd, en deel 1 van stap 5:
zoekopdrachten starten en volgen, kandidaten, besluiten (met tellen per week) en opruimen. Live via SearXNG gaven
DuckDuckGo en Bing op 10-11 allebei niets (blokkade); de backend zette de bron toen netjes 15 minuten dicht.
Daarna deel 2 van stap 5: export (JSON en CSV) met exportlog, foutenlog, de beheer-endpoints en `state` bij
`GET /search-methods` (met de echte SearXNG getest: `/healthz` werkt). Het fouten- en exportlog blijven standaard
180 dagen staan (`RETENTION_LOG_DAYS`); die termijn is een aanname.

**Stand 13-11-2026:** stap 5 is helemaal gemerged (#240 t/m #243). Stap 1 van besluit 9 is gebouwd: pdf, docx en
tekst lezen, en het zoekprofiel met regels (getest op een verzonnen vacature in de opbouw van Werken voor Nederland).
Daarna: het taalmodel (eerst de modelkeuze, #167) en de controle op scherm 3 (met Levi).

**Stand 17-11-2026:** stap 2 van besluit 9 is gebouwd (branch `feat/167-taalmodel-vacature`): Ollama in Docker
Compose (start alleen mee met `--profile ai`), een client met time-out, een prompt met versie, bewaking van invoer en
uitvoer (ook tegen prompt-injectie), de analyse als lange taak (202 en pollen), en `criteria` bij `POST /searches`.
Het taalmodel staat standaard uit; zonder model werkt alles zoals in stap 1. De modelkeuze (#167) wacht op de meting
met `scripts/compare_models.py` (`docs/referentie/modelkeuze-taalmodel.md`). Daarna: scherm 3 (Levi) en ORCID.

## 5. Niet bouwen

Ingelogd LinkedIn automatiseren of LinkedIn zelf scrapen, besloten groepen uitlezen, Google-resultatenpagina's direct
scrapen (de Google-engine staat in SearXNG uit), CAPTCHA's of bot-detectie omzeilen, geschiktheidsscores.

## 6. Open vragen

- [ ] Scoring-velden leeg laten: akkoord van Joran (besluit 1)
- [ ] Instellingen per bron op scherm 3: afstemmen met Levi
- [ ] Toets privacy officer (#165) voor LinkedIn X-ray, Exa, Serper, Brave en GitHub
- [ ] Bewaartermijn van het fouten- en exportlog (nu 180 dagen, `RETENTION_LOG_DAYS`): privacy officer (#165)
- [ ] Afwijzen en de cache: een afgewezen kandidaat is direct weg, maar het bronantwoord met zijn profiel blijft tot
      `CACHE_TTL_DAYS` (7) in de cache en komt bij dezelfde zoekterm terug. Mag dat, of korter (0 = uit)? (#165,
      review van Joran op #241)
- [ ] AVG-grondslag: functionaris gegevensbescherming
- [ ] Hosting en CD; waar draait de nachtelijke rooktest (SearXNG draait lokaal)
- [ ] LinkedIn X-ray via SearXNG (getest 06-11-2026): Bing negeert `site:` en DuckDuckGo gaf een CAPTCHA, dus 0
      profielen. Wachten tot DuckDuckGo weer werkt, Bing uit `SEARXNG_ENGINES` halen, of Brave aanzetten (na #165)?
