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

| Dienst | Adres (alleen op je eigen computer) |
|---|---|
| Backend, OpenAPI | http://localhost:8000/docs |
| Status | http://localhost:8000/health |
| PostgreSQL | localhost:5432 |
| SearXNG | http://localhost:8888 |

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

| Map | Wat erin staat |
|---|---|
| `app/main.py` | De app: `create_app()` zet alles in elkaar |
| `app/cli.py` | Gebruikers aanmaken vanaf de opdrachtregel |
| `app/api/` | Endpoints. `health.py` (`/health`), `v1/` (alles onder `/api/v1`), `deps.py` (ingelogd, rol) |
| `app/core/` | Instellingen (`config.py`), fouten (`errors.py`), logging (`logging.py`), correlationId (`middleware.py`), wachtwoorden en tokens (`security.py`), CSRF (`csrf.py`) |
| `app/db/` | Databaseverbinding, modellen en Alembic-migraties |
| `app/schemas/` | Wat de API in- en uitgaat (Pydantic, JSON in camelCase) |
| `app/sources/` | De bronnen: één bestand per bron, met dezelfde interface (`base.py`) |
| `app/ai/` | Het taalmodel: client voor OpenAI (`openai_client.py`), de vacature-analyse met bewaking (`vacancy.py`) en de prompts met versie (`prompts/`) |
| `app/services/` | Gedeelde limiet per dienst, HTTP-client, cache, vacature lezen en analyseren, zoekopdrachten uitvoeren, samenvoegen, export, foutenlog, status per bron en opruimen |
| `tests/` | pytest, alleen met verzonnen gegevens; voorbeeldantwoorden van diensten in `tests/fixtures/`, verzonnen vacatures in `tests/fixtures/vacatures/` |
| `scripts/` | Hulpjes voor ontwikkelaars, niet in het Docker-image. `compare_models.py` vergelijkt taalmodellen |

## Inloggen en rechten (#156)

Volgens `docs/backend-contract.md` (endpoint 1–3) en de featurekaart van scherm 1.

| Endpoint | Wat |
|---|---|
| `POST /api/v1/auth/login` | `{email, password}` (alleen JSON). `200` met `{id, email, role}` en de sessiecookie. `401` met dezelfde melding bij een onbekend e-mailadres en een verkeerd wachtwoord. `429` na te veel mislukte pogingen, met `Retry-After` |
| `POST /api/v1/auth/logout` | `204` en de cookie gewist. `401` als de sessie al verlopen was |
| `GET /api/v1/auth/me` | De ingelogde gebruiker, of `401` |
| `GET /api/v1/health` | Alleen de beheerder (`403` voor een recruiter). Altijd `200`, met per onderdeel `up`/`down` |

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

| Endpoint | Wat |
|---|---|
| `POST /api/v1/vacancies/analyses` | Formulier (multipart): `vacancyText` of `vacancyFile`. `202` met een id en meteen het voorstel van de vaste regels (functie, eisen, opleidingsniveau, certificaten). Met het taalmodel aan is `status` nog `running` |
| `GET /api/v1/vacancies/analyses/{id}` | `202` zolang het taalmodel bezig is, daarna `200` met het voorstel; `aiGenerated` zegt of het model meewerkte (AI-label). Van een ander of na een kwartier: `404` |
| `GET /api/v1/searches` | De eigen zoekopdrachten, nieuwste eerst |
| `POST /api/v1/searches` | Formulier (multipart): `region` (`nl`/`eu`), `methodIds` (één of meer), en óf `criteria` (het gecontroleerde zoekprofiel als JSON), óf `vacancyText` of `vacancyFile` (pdf of docx, max. 5 MB). `202` met `{id}`; de zoekopdracht loopt op de achtergrond. `429` boven `SEARCHES_PER_HOUR` |
| `GET /api/v1/searches/{id}` | Status, met per zoekmethode `methodId`, `name`, `status`, `candidateCount` en (bij een fout of waarschuwing) een Nederlandse `message`, plus het zoekprofiel (`criteria`). `202` zolang hij loopt, daarna `200` |
| `GET /api/v1/searches/{id}/candidates` | De kandidaten die nog niet zijn afgewezen |
| `GET /api/v1/candidates/{id}` | Eén kandidaat |
| `PATCH /api/v1/candidates/{id}` | `{decision?: "approved" \| "rejected", mailDraft?}`. Afwijzen verwijdert de kandidaat direct |

- **Vacature lezen** (`services/vacancy_file.py`): geplakte tekst, of een pdf of docx van max. 5 MB, herkend aan de
  inhoud. Max. 20 pagina's en 50.000 tekens; een zip-bom, een pdf met wachtwoord of een scan zonder tekst geeft een
  nette melding (`413`, `415` of `422`, met `vacancyFile` in `invalidParams`). Een link kan nog niet (`422`).
- **Van vacature naar zoekprofiel** (`services/vacancy.py`, vaste regels): de titel na `Functie:` of de eerste
  regel die op een titel lijkt; daaruit de functie (zonder `(36 uur)` en zonder wat na ` - ` of ` bij ` komt). De eisen
  onder kopjes als "Wat vragen wij" en "Functie-eisen", met het soort eis en of het een pré is; het opleidingsniveau
  (ook uit "Opleidingsniveau: HBO") en certificaten zoals BOA. Werkt het best bij de opbouw van Werken voor Nederland.
  Een regel die in een pdf midden in een zin afbreekt, plakt de backend weer aan de vorige vast. Staat het taalmodel
  aan, dan verbetert dat het voorstel (zie "Taalmodel" hieronder).
- **Gecontroleerd profiel:** de recruiter controleert het voorstel op scherm 3 en stuurt het mee als `criteria`. De
  backend controleert het opnieuw (vorm, lengtes) en haalt er contactgegevens en dubbele titels uit.
- **Per bron** (`options_for_vacancy()`): LinkedIn X-ray zoekt op de functie (en andere namen ervoor, OF); eisen
  maken een X-ray-zoekopdracht te smal. Exa krijgt ook het niveau en de certificaten, bijv. "Inspecteur natuur die
  werkt in Nederland, met hbo-niveau en BOA".
- **Privacy:** de vacaturetekst en het bestand bewaren en loggen we niet (er kan een contactpersoon in staan). Het
  zoekprofiel staat bij de zoekopdracht, zonder e-mailadressen, telefoonnummers en links.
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

Een taalmodel via de API van OpenAI verbetert het voorstel van de vaste regels: een nettere functietitel, andere namen
voor de functie (ook de Engelse, voor zoeken in de EU) en eisen uit een vacature zonder vaste opbouw. Het staat
standaard uit.

**Let op:** OpenAI is een Amerikaanse dienst. Naar het model gaat alleen de vacaturetekst zonder contactgegevens (zie
**Invoer** hieronder), nooit gegevens van kandidaten. Dit wijkt af van "het taalmodel draait lokaal" in `AGENTS.md`
§3 en de AOE (§4.3).

Zet in `.env`: `AI_ENABLED=true`, `OPENAI_API_KEY=<sleutel van platform.openai.com>` en `OPENAI_MODEL` (bijv.
`gpt-4.1-mini`), en herstart de backend. De sleutel staat alleen in `.env`: nooit in de code of de log.

| Instelling | Standaard | Wat |
|---|---|---|
| `AI_ENABLED` | `false` | Het taalmodel gebruiken |
| `OPENAI_API_KEY` | – | De sleutel van OpenAI (alleen in `.env`) |
| `OPENAI_MODEL` | – | Het model, bijv. `gpt-4.1-mini` |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | Adres van de API |
| `AI_TIMEOUT_SECONDS` | `60` | Zo lang mag het model over één vacature doen |

- **Lange taak:** een analyse geeft `202` en loopt op de achtergrond (`services/vacancy_analyses.py`). Alleen in het
  geheugen, max. een kwartier, alleen voor de eigen gebruiker. Er lopen max. vier analyses tegelijk naar OpenAI; per
  gebruiker max. twee (daarboven `429`).
- **Invoer** (`app/ai/vacancy.py`): naar het model gaan alleen de titel, de inleiding, de taken en de eisen. Delen over
  contact, sollicitatie, organisatie en arbeidsvoorwaarden vallen weg; e-mailadressen, telefoonnummers en links ook.
- **Prompt-injectie** (OWASP LLM01): de vacature staat tussen `<vacancy>`-tekens, de prompt zegt dat opdrachten erin
  genegeerd worden, en het antwoord moet JSON zijn volgens een vast schema (Structured Outputs, `strict`). Een functietitel moet bovenaan de
  vacature staan en een eis of certificaat bij de eisen; anders valt hij af.
- **Terugval:** mislukt het (sleutel fout, tegoed op, te traag, geen geldig antwoord), dan blijft het voorstel van de regels staan,
  met een melding voor de recruiter. De reden staat in het foutenlog van scherm 8.
- **Prompt met versie:** `app/ai/prompts/vacancy_profile_v1.md`. Een nieuwe prompt = een nieuw bestand. Model en
  promptversie staan in de log en in het antwoord (`modelVersion`).
- **Log:** model, duur, aantallen tokens en eisen. Nooit tekst uit de vacature of uit het antwoord van het model.
- **Status:** met het taalmodel aan heeft `GET /api/v1/health` de check `ai-model` (werkt de sleutel en bestaat het
  model; kost geen tegoed, 30 seconden onthouden).
- **Modellen vergelijken:** `OPENAI_API_KEY=... python -m scripts.compare_models --models <model> <model>` meet op
  zes verzonnen vacatures (`tests/fixtures/vacatures/`) of functie, niveau en eisen kloppen, en hoe lang het duurt.

## Export (scherm 7, #163)

| Endpoint | Wat |
|---|---|
| `GET /api/v1/searches/{id}/export` | JSON zoals `ExportData` van de frontend: alleen de goedgekeurde kandidaten, met precies de velden van `ExportCandidate`. De frontend maakt er het Word-bestand van |
| `GET /api/v1/searches/{id}/export.csv` | Dezelfde kandidaten als CSV met `;` en UTF-8 met BOM (opent goed in Excel), met de kolommen van `kandidaten_bulk.py` plus `land` en `overig` |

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

| Endpoint | Wat |
|---|---|
| `GET /api/v1/search-methods` | Per zoekmethode ook `state` (`up`/`down`) en `stateReason`. Voor iedereen die is ingelogd (scherm 3 en 8) |
| `GET /api/v1/admin/model-quality` | De laatste 8 ISO-weken, oudste eerst, ook weken zonder besluiten. `averageScore` en `modelVersion` zijn `null` (geen AI) |
| `GET /api/v1/admin/errors` | De laatste 20 fouten, nieuwste eerst, met `correlationId` (en `methodId` als de fout bij een zoekmethode hoort) |
| `GET /api/v1/admin/exports` | De laatste 50 exports, nieuwste eerst (en `format`: `json` of `csv`) |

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

| Bron | Gebaseerd op | Status |
|---|---|---|
| `linkedin-xray` | `linkedin_zoeken.py` | Klaar. Via SearXNG; Brave en Serper staan uit (#165) |
| `exa` | `exa_zoeken.py` | Klaar, maar staat uit tot #165. Gecontroleerd met docs.exa.ai (06-11-2026); niet live getest |
| `orcid`, `github` | `orcid_zoeken.py`, `github_zoeken.py` | Stap 6 |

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

| Instelling | Standaard | Wat |
|---|---|---|
| `ENABLED_SOURCES` | `linkedin-xray` | Bronnen die aan staan, met komma's |
| `XRAY_PROVIDERS` | `searxng` | Zoekmachines voor LinkedIn X-ray, in volgorde van voorkeur (`searxng`, `brave`, `serper`) |
| `SEARXNG_URL` | – | Adres van SearXNG (Docker Compose: `http://searxng:8080`) |
| `SEARXNG_ENGINES` | `duckduckgo,bing` | Zoekmachines binnen SearXNG |
| `BRAVE_API_KEY`, `SERPER_API_KEY` | – | Sleutels; alleen gebruikt als de dienst in `XRAY_PROVIDERS` staat |
| `EXA_KEY` (of `EXA_API_KEY`) | – | Sleutel voor Exa; alleen gebruikt als `exa` in `ENABLED_SOURCES` staat |
| `CACHE_TTL_DAYS` | `7` | Hoe lang de cache een antwoord bewaart (0 = uit, max. 28) |
| `SOURCE_COOLDOWN_MINUTES` | `15` | Hoe lang een dienst dicht blijft na een blokkade |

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
