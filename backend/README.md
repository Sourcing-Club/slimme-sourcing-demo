# Backend – Slimme Sourcing

Python + FastAPI + PostgreSQL. De backend zoekt openbare kandidaatprofielen in meerdere bronnen, voegt ze samen en
levert ze aan de frontend. Hij geeft **geen geschiktheidsscores**: de recruiter beslist.
Plan en stappen: [docs/plannen/issam-zoekbackend.md](../docs/plannen/issam-zoekbackend.md).

Er staan nu:

- stap 1: het skelet (`/health`, foutafhandeling, logging, PostgreSQL, Docker Compose en de pipeline);
- stap 2 en 3: de bronnen LinkedIn X-ray en Exa, met gedeelde limiet, cache en `GET /api/v1/search-methods`;
- stap 4: inloggen en rechten (`/api/v1/auth/...`, rollen recruiter en beheerder, `GET /api/v1/health`);
- stap 5: zoekopdrachten starten en volgen, kandidaten, besluiten, opruimen, export (JSON en CSV) en de
  beheer-endpoints voor scherm 8 (besluiten per week, foutenlog, exportlog, status per zoekmethode).

## Starten met Docker Compose

Vanuit de hoofdmap van de repo:

```bash
cp .env.example .env          # vul POSTGRES_PASSWORD en SEARXNG_SECRET in
docker compose up -d --build
```


| Dienst           | Adres (alleen op je eigen computer) |
| ---------------- | ----------------------------------- |
| Backend, OpenAPI | http://localhost:8000/docs          |
| Status           | http://localhost:8000/health        |
| PostgreSQL       | localhost:5432                      |
| SearXNG          | http://localhost:8888               |

Draait er al een andere SearXNG op poort 8888? Stop die, of zet `SEARXNG_HOST_PORT` in `.env` op een andere poort.

Accounts maken (er is geen registratiescherm):

```bash
docker compose exec backend python -m app.cli create-user naam@voorbeeld.nl --role admin   # vraagt om het wachtwoord
docker compose exec backend python -m app.cli seed-test-users   # alleen lokaal; wachtwoord uit SEED_PASSWORD
```

De testaccounts zijn dezelfde verzonnen accounts als in de nep-backend van de frontend: `recruiter@example.org` en
`beheerder@example.org`.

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


| Map             | Wat erin staat                                                                                                                                                               |
| --------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `app/main.py`   | De app:`create_app()` zet alles in elkaar                                                                                                                                    |
| `app/cli.py`    | Gebruikers aanmaken vanaf de opdrachtregel                                                                                                                                   |
| `app/api/`      | Endpoints.`health.py` (`/health`), `v1/` (alles onder `/api/v1`), `deps.py` (ingelogd, rol)                                                                                  |
| `app/core/`     | Instellingen (`config.py`), fouten (`errors.py`), logging (`logging.py`), correlationId (`middleware.py`), wachtwoorden en tokens (`security.py`), CSRF (`csrf.py`)          |
| `app/db/`       | Databaseverbinding, modellen en Alembic-migraties                                                                                                                            |
| `app/schemas/`  | Wat de API in- en uitgaat (Pydantic, JSON in camelCase)                                                                                                                      |
| `app/sources/`  | De bronnen: één bestand per bron, met dezelfde interface (`base.py`)                                                                                                       |
| `app/ai/`       | Het taalmodel: client voor Open WebUI (`openwebui.py`), de matcher met Kev (`kev.py`), de vacature-analyse met bewaking (`vacancy.py`) en de prompts met versie (`prompts/`) |
| `app/services/` | Gedeelde limiet per dienst, HTTP-client, cache, vacature lezen en analyseren, zoekopdrachten uitvoeren, samenvoegen, export, foutenlog, status per bron en opruimen          |
| `tests/`        | pytest, alleen met verzonnen gegevens; voorbeeldantwoorden van diensten in`tests/fixtures/`, verzonnen vacatures in `tests/fixtures/vacatures/`                              |
| `scripts/`      | Hulpjes voor ontwikkelaars, niet in het Docker-image.`compare_models.py` vergelijkt taalmodellen                                                                             |

## Inloggen en rechten (#156)

Volgens `docs/backend-contract.md` (endpoint 1–3) en de featurekaart van scherm 1.


| Endpoint                   | Wat                                                                                                                                                                                                                            |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `POST /api/v1/auth/login`  | `{email, password}` (alleen JSON). `200` met `{id, email, role}` en de sessiecookie. `401` met dezelfde melding bij een onbekend e-mailadres en een verkeerd wachtwoord. `429` na te veel mislukte pogingen, met `Retry-After` |
| `POST /api/v1/auth/logout` | `204` en de cookie gewist. `401` als de sessie al verlopen was                                                                                                                                                                 |
| `GET /api/v1/auth/me`      | De ingelogde gebruiker, of`401`                                                                                                                                                                                                |
| `GET /api/v1/health`       | Alleen de beheerder (`403` voor een recruiter). Altijd `200`, met per onderdeel `up`/`down`                                                                                                                                    |

- **Wachtwoorden** als Argon2id-hash. **Sessie** in de tabel `sessions`: in de cookie staat een willekeurig token, in de
  database alleen de sha256 ervan. Een sessie duurt max. 8 uur (`SESSION_MAX_HOURS`), ook als je actief bent.
- **Cookie** `sourcing_session`: `HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/`, `Max-Age` = sessieduur.
- **Afschermen is de standaard.** Een router uit `api_router()` geeft `401` zonder sessie; met `access="admin"`
  `403` voor een recruiter. Alleen `access="public"` is open (alleen inloggen gebruikt dat). `/health` (zonder
  `/api/v1`) blijft open voor Docker, met alleen `ok`/`down`.
- **Rem op inlogpogingen:** na `LOGIN_MAX_ATTEMPTS` (5) mislukte pogingen per e-mailadres binnen
  `LOGIN_WINDOW_MINUTES` (15) volgt `429`; per IP-adres mag het 4 keer zo vaak. De tellers staan in het geheugen.
- **CSRF:** `SameSite=Lax`, en elke POST, PUT, PATCH of DELETE van een andere herkomst (`Origin` of
  `Sec-Fetch-Site`) krijgt `403`. Toegestane herkomst: `ALLOWED_ORIGINS`. Alleen JSON waar mogelijk; `POST /searches`
  stuurt een bestand en valt daarom onder de herkomstcontrole.
- **Logs:** wel `userId` en rol bij inloggen, nooit het e-mailadres of wachtwoord.

## Zoekopdrachten en kandidaten (#164)

Volgens `docs/backend-contract.md` (endpoint 4 en 5) en de types van Joran voor scherm 4–6 (`frontend/api/types.ts`).


| Endpoint                               | Wat                                                                                                                                                                                                                                                                           |
| -------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `POST /api/v1/vacancies/analyses`      | Formulier (multipart): precies één van`vacancyText`, `vacancyFile` (pdf of docx) of `vacancyUrl` (alleen een vacature op werkenvoornederland.nl). `202` met een id en `status: running`; het taalmodel maakt op de achtergrond de eisen en zoektermen. Taalmodel uit: `503` |
| `GET /api/v1/vacancies/analyses/{id}`  | `202` zolang het taalmodel bezig is, daarna `200` met `status: done` en het voorstel in `profile` (`searchTerms`, de beste eerst, en `requirements`), of `status: failed` met een `message`. Van een ander of na een kwartier: `404`                                          |
| `GET /api/v1/searches`                 | De eigen zoekopdrachten, nieuwste eerst                                                                                                                                                                                                                                       |
| `POST /api/v1/searches`                | Formulier (multipart):`region` (`nl`/`eu`), `methodIds` (één of meer) en precies één van `vacancyText`, `vacancyFile` of `vacancyUrl`. `202` met `{id}`; op de achtergrond maakt het taalmodel het zoekprofiel en zoeken de bronnen ermee. Taalmodel uit: `503`. `429` boven `SEARCHES_PER_HOUR`  |
| `GET /api/v1/searches/{id}`            | Status, met per zoekmethode`methodId`, `name`, `status`, `candidateCount` en (bij een fout of waarschuwing) een Nederlandse `message`, plus het zoekprofiel (`criteria`). `202` zolang hij loopt, daarna `200`                                                                |
| `GET /api/v1/searches/{id}/candidates` | De kandidaten die nog niet zijn afgewezen                                                                                                                                                                                                                                     |
| `GET /api/v1/candidates/{id}`          | Eén kandidaat                                                                                                                                                                                                                                                                |
| `PATCH /api/v1/candidates/{id}`        | `{decision?: "approved" | "rejected", mailDraft?}`. Afwijzen verwijdert de kandidaat direct                                                                                                                                                                                   |

- **Vacature lezen:** geplakte tekst; een pdf of docx van max. 5 MB, herkend aan de inhoud
  (`services/vacancy_file.py`; max. 20 pagina's en 50.000 tekens, een zip-bom, een pdf met wachtwoord of seen scan
  zonder tekst geeft `413`, `415` of `422` met `vacancyFile` in `invalidParams`); of een link naar een vacature op
  werkenvoornederland.nl (`services/vacancy_page.py`). Van die pagina gaat alles behalve scripts, stijlen, menu's,
  footer en cookiemelding naar het taalmodel. Een andere site geeft `422`, een site die niet antwoordt `502` (met
  `vacancyUrl` in `invalidParams`).
- **Van vacature naar zoekprofiel:** alleen met het taalmodel (zie "Taalmodel" hieronder), geen vaste regels meer.
  Het profiel heeft `searchTerms` (1–5, de beste eerst), `searchTermsEnglish` (0–5, alleen bij de EU), `requirements` (eisen met soort en of het een pré is) en
  `educationLevel`.
- **Automatisch (voorlopig):** `POST /searches` neemt de vacature aan en zet de zoekopdracht meteen op `running`
  met de titel "Vacature wordt geanalyseerd". Op de achtergrond maakt het taalmodel het zoekprofiel; daarna krijgt
  de zoekopdracht de titel en `criteria` van het model en zoeken de bronnen. Er zit (nog) geen controle door de
  recruiter tussen; die stap komt later (dan via `POST /vacancies/analyses`). Mislukt de analyse, dan is de
  zoekopdracht `failed` met de reden bij elke bron en in het foutenlog.
- **Per bron** (`options_for_vacancy()`): LinkedIn X-ray zoekt op alle zoektermen (OF); eisen maken een
  X-ray-zoekopdracht te smal. Exa krijgt de beste twee zoektermen en het niveau, bijv. "Inspecteur natuur of
  Toezichthouder natuur die werkt in Nederland, met hbo-niveau".
  Bij de EU tellen ook de Engelse zoektermen mee, om en om met de Nederlandse (`VacancyProfile.terms_for()`). LinkedIn
  X-ray laat de laatste weg als de zoekopdracht te lang wordt; Exa krijgt de beste Nederlandse en de beste Engelse.
  ORCID zoekt op alle zoektermen (OF): alle woorden van een term moeten op het profiel staan, niet per se naast
  elkaar. Profielen met de letterlijke term komen eerst.
- **Bewaren:** de vacaturetekst en het bestand bewaren en loggen we niet. Het zoekprofiel staat bij de zoekopdracht.
- **Uitvoeren:** alle gekozen bronnen tegelijk, elk met `SOURCE_TIMEOUT_SECONDS`. Een bron die faalt krijgt `failed`
  en een melding; de andere resultaten blijven. Alleen als alle bronnen falen, is de zoekopdracht `failed`.
- **Samenvoegen** op de profiellink (bij LinkedIn de slug), nooit op naam (`services/merge.py`).
- **Geen AI-score:** `score`, `explanation`, `summary` en `mailDraft` zijn `null`, `requirements` is `[]`.
  Extra velden: `location` en `details` (bijv. opleiding uit Exa).
- **Toegang:** een zoekopdracht of kandidaat van een ander geeft `404`.
- **Grenzen:** max. `SEARCHES_PER_HOUR` (20) zoekopdrachten per gebruiker per uur; daarboven `429` met
  `Retry-After` (met Exa aan kost elke zoekopdracht tegoed). Een verzoek mag max. 6 MB zijn (een vacaturebestand
  max. 5 MB); daarboven `413`, ook zonder `Content-Length`.
- **Besluiten tellen:** het eerste besluit over een kandidaat telt mee per ISO-week in Nederlandse tijd (tabel
  `decision_stats`, alleen aantallen) voor `GET /admin/model-quality`. Twee besluiten tegelijk over dezelfde
  kandidaat tellen één keer: de kandidaat is vergrendeld tot de commit (`SELECT ... FOR UPDATE`).
- **Afwijzen en de cache:** een afgewezen kandidaat is direct weg uit de database, maar het antwoord van de bron
  waarin hij stond, blijft tot `CACHE_TTL_DAYS` (7) in de cache. Bij een nieuwe zoekopdracht met dezelfde zoekterm
  komt het profiel dus terug. Vraag voor de privacy officer (#165); `CACHE_TTL_DAYS=0` zet de cache uit.
- **Opruimen:** elk uur zoekopdrachten na `RETENTION_SEARCH_DAYS` (30), kandidaten na `RETENTION_CANDIDATE_DAYS` (28),
  verlopen cache en sessies, en het fouten- en exportlog na `RETENTION_LOG_DAYS` (180, een aanname tot de privacy
  officer een termijn geeft, #165). Zoekopdrachten die liepen tijdens een herstart, staan na het opstarten op `failed`.
  Staat een zoekopdracht na 30 minuten nog op `running` (bijv. de database was weg toen hij klaar was), dan zet het
  opruimen hem op `failed`.

## Taalmodel: vacature analyseren (#167)

Een taalmodel in onze eigen Open WebUI maakt van elke vacature (tekst, bestand of link) de eisen en de zoektermen.
Er is geen terugval op vaste regels: zonder taalmodel geeft de analyse `503`. Open WebUI draait op een eigen server in
de EU; er gaat niets naar een externe AI-dienst (AGENTS.md §3). Het staat standaard uit.

De backend gebruikt de OpenAI-compatibele API van Open WebUI: `POST /api/chat/completions` (met een JSON-schema in
`response_format`) en `GET /api/models` voor de status. Een API-sleutel maak je in Open WebUI onder Instellingen →
Account → API-sleutels (de beheerder moet API-sleutels aanzetten).

Zet in `.env`: `AI_ENABLED=true`, `OPENWEBUI_URL`, `OPENWEBUI_API_KEY` en `OPENWEBUI_MODEL` (het id van het model in
Open WebUI; de keuze staat in `docs/referentie/modelkeuze-taalmodel.md`), en herstart de backend.

Let op: Open WebUI bepaalt zelf de contextlengte van het model (bij een Ollama-model achter Open WebUI standaard klein).
Zet bij het model in Open WebUI (Geavanceerde parameters) `num_ctx` op minstens 16384, anders past een hele
vacaturepagina er niet in.


| Instelling           | Standaard | Wat                                                                                    |
| -------------------- | --------- | -------------------------------------------------------------------------------------- |
| `AI_ENABLED`         | `false`   | Het taalmodel gebruiken                                                                |
| `OPENWEBUI_URL`      | –        | Adres van Open WebUI, zonder`/api`                                                     |
| `OPENWEBUI_API_KEY`  | –        | API-sleutel uit Open WebUI. Alleen in`.env`, nooit in code of log                      |
| `OPENWEBUI_MODEL`    | –        | Het model zoals Open WebUI het noemt (id uit`GET /api/models`), bijv. `ministral-3:3b` |
| `AI_TIMEOUT_SECONDS` | `180`     | Zo lang mag het model over één vacature doen (zonder videokaart ruim een minuut)     |

- **Lange taak:** een analyse geeft `202` en loopt op de achtergrond (`services/vacancy_analyses.py`). Alleen in het
  geheugen, max. een kwartier, alleen voor de eigen gebruiker. Het model doet één vacature tegelijk; per gebruiker
  lopen er max. twee (daarboven `429`).
- **Invoer** (`app/ai/vacancy.py`): de hele vacature (max. 24.000 tekens, een hele vacaturepagina), zonder lege
  regels en dubbele spaties.
- **Prompt-injectie** (OWASP LLM01): de vacature staat tussen `<vacancy>`-tekens, de prompt zegt dat opdrachten erin
  genegeerd worden, en het antwoord moet JSON zijn volgens een vast schema.
- **Uitvoer:** zoektermen (max. 5, max. 6 woorden, zonder dubbelen, in de volgorde van het model) en eisen (max. 20).
  Bij `region=eu` ook max. 5 Engelse zoektermen; geeft het model er minder, dan gaat de analyse gewoon door.
  Geen zoekterm of geen eisen: de analyse mislukt.
- **Als het mislukt** (model weg, te traag, geen geldig antwoord): `status: failed` met een melding voor de recruiter.
  De reden staat in het foutenlog van scherm 8.
- **Prompt met versie:** `app/ai/prompts/vacancy_profile_v3.md`, met het stuk over zoektermen per regio in
  `vacancy_profile_v3_terms_nl.md` en `_terms_eu.md`. Een nieuwe prompt = een nieuw bestand. Model en
  promptversie staan in de log en in het antwoord (`modelVersion`).
- **Log:** model, duur, aantallen tokens en eisen. Nooit tekst uit de vacature of uit het antwoord van het model.
- **Status:** met het taalmodel aan heeft `GET /api/v1/health` de check `ai-model` (werkt de sleutel en staat het model
  in Open WebUI; kost geen rekentijd, 30 seconden onthouden).
- **Modellen vergelijken:** `python -m scripts.compare_models --models <model> <model>` meet op zes verzonnen vacatures
  (`tests/fixtures/vacatures/`) of de beste zoekterm, het niveau en de eisen kloppen, en hoe lang het duurt.

## Kev: kandidaten beoordelen (matching)

Kev (github.com/jaredpalmer/kev, Apache-2.0) is een lokaal beslismodel. Het beoordeelt elke kandidaat op elke eis uit
het zoekprofiel: per eis één keuzevraag met `met`, `partial`, `unknown` of `not_met`. Het meest waarschijnlijke
antwoord wordt de status, Kev's `confidence` de zekerheid. Groep, score en uitleg volgen daaruit met vaste regels
(`app/services/matching.py`). Kev ziet alleen beroepsgegevens: geen naam, woonplaats of links.

Kev start standaard mee met `docker compose up -d --build`. De eerste keer bouwt Compose een groot image (PyTorch) en
downloadt Kev het model; volg dat met `docker compose logs -f kev`. Zet wel een zelfverzonnen `KEV_API_KEY` in `.env`.
Matching uit: `KEV_URL=` (leeg) in `.env`.


| Variabele                  | Standaard                 | Betekenis                                                                                                                         |
| -------------------------- | ------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `KEV_URL`                  | Compose:`http://kev:8009` | Adres van Kev (buiten Docker:`http://localhost:8009`). Leeg: de matching staat uit en de AI-velden van een kandidaat blijven leeg |
| `KEV_API_KEY`              | –                        | Sleutel voor Kev (`Authorization: Bearer`). Dezelfde voor backend en container                                                    |
| `KEV_MODEL`                | `kev-0.8b`                | De modelversie die de backend bij de zoekopdracht opslaat (scherm 8)                                                              |
| `KEV_RUN`                  | `jaredpalmer/kev-0.8b`    | Welk model de container laadt.`jaredpalmer/kev-4b` is beter maar wil een videokaart (±14 GB)                                     |
| `KEV_HOST_PORT`            | `8009`                    | Poort van Kev op deze computer (alleen 127.0.0.1)                                                                                 |
| `MATCHING_TIMEOUT_SECONDS` | `60`                      | Zo lang mag het beoordelen van één zoekopdracht duren; daarna zonder beoordeling                                                |

- **Taal:** Kev is in het Engels getraind. De vaste vraagtekst is Engels, de eisen en profielen gaan in hun eigen
  taal mee. Hoe goed dat werkt op Nederlands is nog niet gemeten (`docs/referentie/modelkeuze-taalmodel.md`).
- **Fout of te traag:** de zoekopdracht is toch klaar, met kandidaten zonder beoordeling (`matchStatus: failed`). Op
  een cpu kan 60 seconden krap zijn bij veel kandidaten: Kev krijgt er 2 tegelijk (`app/services/rate_limit.py`).

## Export (scherm 7, #163)


| Endpoint                               | Wat                                                                                                                                                               |
| -------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `GET /api/v1/searches/{id}/export`     | JSON zoals`ExportData` van de frontend: alleen de goedgekeurde kandidaten, met precies de velden van `ExportCandidate`. De frontend maakt er het Word-bestand van |
| `GET /api/v1/searches/{id}/export.csv` | Dezelfde kandidaten als CSV met`;` en UTF-8 met BOM (opent goed in Excel), met de kolommen van `kandidaten_bulk.py` plus `land` en `overig`                       |

- `409` zolang de zoekopdracht loopt; een zoekopdracht van een ander geeft `404`.
- **Exportlog:** elke export staat in de tabel `export_log`: wie (id en e-mailadres van de medewerker), welke
  zoekopdracht (id en titel), hoe laat, welk formaat en hoeveel kandidaten. Geen kandidaatgegevens. Lukt het
  vastleggen niet, dan is er ook geen export. Het log blijft staan als de zoekopdracht al is opgeruimd.
- **CSV-injectie:** een cel die met `=`, `+`, `-`, `@`, tab of CR begint, krijgt een `'` ervoor. Zo voert een
  spreadsheet tekst van internet (bijv. een profieltitel) nooit uit als formule.
- `Cache-Control: no-store`: de browser bewaart de export niet in zijn cache.

## Beheer (scherm 8)

Volgens `docs/backend-contract.md` (endpoint 6–10). De endpoints onder `/api/v1/admin` zijn alleen voor de beheerder
(`403` voor een recruiter).


| Endpoint                          | Wat                                                                                                                     |
| --------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| `GET /api/v1/search-methods`      | Per zoekmethode ook`state` (`up`/`down`) en `stateReason`. Voor iedereen die is ingelogd (scherm 3 en 8)                |
| `GET /api/v1/admin/model-quality` | De laatste 8 ISO-weken, oudste eerst, ook weken zonder besluiten.`averageScore` en `modelVersion` zijn `null` (geen AI) |
| `GET /api/v1/admin/errors`        | De laatste 20 fouten, nieuwste eerst, met`correlationId` (en `methodId` als de fout bij een zoekmethode hoort)          |
| `GET /api/v1/admin/exports`       | De laatste 50 exports, nieuwste eerst (en`format`: `json` of `csv`)                                                     |

- **`state`:** `down` als de bron niet is ingesteld, na een blokkade nog dicht is, of als de eigen SearXNG niet
  antwoordt op `/healthz`. Betaalde diensten (Exa, Brave, Serper) vragen we niets, want dat kost tegoed. De backend
  onthoudt de status 30 seconden. Of DuckDuckGo en Bing werken, merkt hij pas bij een zoekopdracht. Verandert de
  status, dan staat dat in de log (`source.state_changed`).
- **Foutenlog** (tabel `error_log`): een bron die faalt (niet bereikbaar, te laat, tegoed op, geblokkeerd) en elke
  onverwachte fout (`500`). Alleen een korte melding die de backend zelf maakt, nooit de tekst van een exception.
  Het `correlationId` is hetzelfde als in de JSON-log: bij een zoekopdracht het id van `POST /searches`, bij een
  `500` het id uit de foutmelding. Een waarschuwing (één zoekmachine werkte niet, wel resultaten) staat er niet in.

## Bronnen

Elke bron is een klasse in `app/sources/` met een optiemodel (dezelfde opties en standaardwaarden als het
script waar hij op is gebaseerd). `GET /api/v1/search-methods` geeft per bron die opties, of de bron is ingesteld
(`available`) en of hij nu werkt (`state`, via `down_reason()` van de bron); scherm 3 kan van de opties zelf
formuliervelden maken.


| Bron              | Gebaseerd op                          | Status                                                                                       |
| ----------------- | ------------------------------------- | -------------------------------------------------------------------------------------------- |
| `linkedin-xray`   | `linkedin_zoeken.py`                  | Klaar. Via SearXNG; Brave en Serper staan uit (#165)                                         |
| `exa`             | `exa_zoeken.py`                       | Klaar, maar staat uit tot #165. Gecontroleerd met docs.exa.ai (06-11-2026); niet live getest |
| `orcid`, `github` | `orcid_zoeken.py`, `github_zoeken.py` | Stap 6                                                                                       |

Hoe een bron zoekt (`app/services/source_runner.py`):

1. **Cache:** dezelfde zoekopdracht (bron, zoekmachine, opties; hoofdletters tellen niet) komt uit PostgreSQL
   zolang hij niet verlopen is. Een antwoord met waarschuwingen (bijv. één zoekmachine viel uit) wordt niet bewaard.
2. **Gedeelde limiet:** per dienst één wachtrij voor alle gebruikers, met het tempo uit de scripts
   (SearXNG 3 s per verzoek, Brave 1,1 s, Serper 0,5 s). Bij 429 wacht hij 2, 4, 8 en 16 s. Blijft de dienst
   weigeren, of geven alle zoekmachines een CAPTCHA, dan gaat de dienst `SOURCE_COOLDOWN_MINUTES` dicht.
3. **Fouten** worden een `SourceError` met een Nederlandse melding: sleutel ontbreekt, sleutel geweigerd,
   tegoed op, niet bereikbaar, tijdelijk geblokkeerd.
4. **Log:** per bron één JSON-regel met status, duur, aantal resultaten, cache en kosten. Geen zoektekst, namen of
   links; een `queryHash` koppelt de regel aan de cache.


| Instelling                        | Standaard         | Wat                                                                                       |
| --------------------------------- | ----------------- | ----------------------------------------------------------------------------------------- |
| `ENABLED_SOURCES`                 | `linkedin-xray`   | Bronnen die aan staan, met komma's                                                        |
| `XRAY_PROVIDERS`                  | `searxng`         | Zoekmachines voor LinkedIn X-ray, in volgorde van voorkeur (`searxng`, `brave`, `serper`) |
| `SEARXNG_URL`                     | –                | Adres van SearXNG (Docker Compose:`http://searxng:8080`)                                  |
| `SEARXNG_ENGINES`                 | `duckduckgo,bing` | Zoekmachines binnen SearXNG                                                               |
| `BRAVE_API_KEY`, `SERPER_API_KEY` | –                | Sleutels; alleen gebruikt als de dienst in`XRAY_PROVIDERS` staat                          |
| `EXA_KEY` (of `EXA_API_KEY`)      | –                | Sleutel voor Exa; alleen gebruikt als`exa` in `ENABLED_SOURCES` staat                     |
| `CACHE_TTL_DAYS`                  | `7`               | Hoe lang de cache een antwoord bewaart (0 = uit, max. 28)                                 |
| `SOURCE_COOLDOWN_MINUTES`         | `15`              | Hoe lang een dienst dicht blijft na een blokkade                                          |

**Let op bij LinkedIn X-ray via SearXNG** (getest op 06-11-2026): Bing negeert `site:linkedin.com/in` en geeft
gewone pagina's terug (de bron filtert die weg). De profielen komen dus van DuckDuckGo. Vraagt DuckDuckGo om een
CAPTCHA, dan levert de bron niets op tot de blokkade voorbij is: wacht een uur. We omzeilen geen CAPTCHA's.
Mojeek staat uit omdat het een CAPTCHA gebruikt, Google omdat we Google-resultaten niet direct scrapen.

**Exa** zoekt in gewone taal ("inspecteur natuur die werkt bij een provincie") in de categorie `people` en geeft
per persoon ook werkervaring en opleiding (`details`: Sinds, Opleiding, Eerdere functies). Wat afwijkt van
`exa_zoeken.py`, volgens de documentatie van Exa: 403 betekent "functie uit of team geblokkeerd" (niet "verkeerde
sleutel"), 402 geldt ook als het budget op is, en bij 503 proberen we het opnieuw. De `warnings` van Exa komen
alleen in de log (code en pad). De kosten per zoekopdracht (`costDollars.total`) staan in de log als `costUsd`.

Een nieuwe bron toevoegen staat bovenaan `app/sources/base.py`.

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
