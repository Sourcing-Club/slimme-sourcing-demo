# AI-gebruikslog – Issam

Bewijs voor: DEV 1–6. Format: [07-ai-gebruikslog.md](../ai-workflow/07-ai-gebruikslog.md). Nieuwste bovenaan.

> **Eerste versie, gemaakt met prompt P9 op 16-11-2026.** De AI vulde in wat hij uit de sessies weet: prompt, output,
> zijn eigen fouten en hoe er gecontroleerd is. De velden met _invullen_ zijn van mij: wat ik overnam, aanpaste en
> afwees, mijn tijd en mijn les. De indicatoren zijn een voorstel.

<!-- Kopieer dit blok voor elke sessie

### JJJJ-MM-DD · #issue titel · stap
- **Fase:** eisen | ontwerp | code | test | uitrol/monitoring | review | advies
- **Indicator:**
- **Tool + model:**
- **Context meegegeven:**
- **Prompt:**
- **Output:**
- **Overgenomen:**
- **Aangepast:**
- **Afgewezen:**
- **Fouten van de AI:**
- **Gecontroleerd met:**
- **Tijd:**
- **Les:**

-->

### 2026-11-16 · #167 Stand van de app en vervolgplan · plan
- **Fase:** eisen + ontwerp
- **Indicator:** DEV 1, DEV 2 (voorstel)
- **Tool + model:** Claude Code (desktop-app) · claude-fable-5-2 · plan-modus (alleen lezen)
- **Context meegegeven:** de sessie tot nu toe, `AGENTS.md`, de featurekaarten van de backend en van scherm 3, 5 en 6,
  de open issues en PR's, `frontend/api/types.ts`
- **Prompt:** "hoe ver zijn we met de app wat moet er nog komen?"
- **Output:** overzicht (wat is af, wat wacht op review, wat ontbreekt) en een vervolgplan in zes stappen. Stap 1 is
  uitgewerkt: de vacature analyseren met een lokaal taalmodel (Ollama). Geen code
- **Overgenomen:** _invullen_ (het plan is op 16-11 goedgekeurd)
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI:**
  - Het endpoint `POST /vacancies/analyze` uit #245 moet alweer anders (202 en pollen). Bij het ontwerp op 13-11 had
    de AI niet gekeken hoe snel een model op een laptop zonder videokaart is
  - De AI gaf niet na elke sessie een samenvatting voor dit log (`AGENTS.md` §6). Het log bleef leeg tot 16-11
- **Gecontroleerd met:** code, featurekaarten, issues en PR's naast elkaar gelegd; de hardware van de laptop opgevraagd
- **Tijd:** _invullen_
- **Les:** _invullen_

### 2026-11-13 · #164 Vacature als tekst of bestand, zoekprofiel met regels · plan en stap 1 (bouwen)
- **Fase:** ontwerp + code + test
- **Indicator:** DEV 2, DEV 3, DEV 4 (voorstel)
- **Tool + model:** Claude Code (desktop-app) · Claude Opus 5.5
- **Context meegegeven:** de sessie tot nu toe, de featurekaarten scherm 3 en backend-ai-bronnen,
  `frontend/features/new-search`, de backendcode
- **Prompt:** "ik wil op zoek gaan met 1 vacature / vacaturetekst als input […] een bestand met tekst, tekst zelf en
  een link, de link hoeft nog niet […] hoe we hier functie en eisen etc uit gaan halen weet ik eerlijk gezegd nog
  niet". Na het plan: "Ja, start stap 1"
- **Output:** een plan in drie stappen (regels, taalmodel, controle op scherm 3). Stap 1 gebouwd: pdf en docx lezen
  (`pypdf`, `python-docx`) met controles op type, grootte, zip-bom, wachtwoord en scans; een zoekprofiel met regels
  (functie, eisen, opleidingsniveau, certificaten); `POST /vacancies/analyze`; het profiel bij de zoekopdracht
  (`criteria`); 52 nieuwe tests · PR #245
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI:**
  - De regels zijn alleen getest op vacatures die de AI zelf verzon, niet op echte NVWA-vacatures
  - De eerste versie zag een veld als "Opleidingsniveau" aan voor de functietitel, en elke regel met een vraagteken
    voor een kopje. Zelf gevonden bij het nalezen en hersteld vóór de tests
- **Gecontroleerd met:** ruff, pytest (301 groen, ook tegen PostgreSQL), `alembic check`, `pip-audit`, CI groen.
  Review: _invullen_ (stond op 16-11 nog open)
- **Tijd:** _invullen_ (de AI werkte ± 17 min, volgens de tijdstempels van de sessie)
- **Les:** _invullen_

### 2026-11-10 · #164 Review van Joran op #241 verwerken · review
- **Fase:** review + code + test
- **Indicator:** DEV 3, DEV 4 (voorstel)
- **Tool + model:** Claude Code (desktop-app) · Claude Opus 5.5
- **Context meegegeven:** de sessie tot nu toe, de review van Joran op #241, `frontend/api/types.ts` van Joran
- **Prompt:** alleen de link naar de review van Joran op #241. Daarna: "Ja, commit en PR"
- **Output:** veldnamen gelijk aan de frontend (`methodId`, `name`), een lock op besluiten (`SELECT ... FOR UPDATE`),
  een grens op uploads (6 MB) en op zoekopdrachten per uur (20), hangende zoekopdrachten na 30 minuten op `failed`,
  en "afwijzen en de cache" als vraag voor #165. 7 nieuwe tests · PR #243
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI (gevonden door de review van Joran):**
  - In #241 gebruikte de AI een eigen veldnaam (`source`), terwijl de frontend `methodId` en `name` verwachtte. Hij
    schreef het verschil op in het contract in plaats van het gelijk te trekken
  - Geen grens op de grootte van een upload, geen grens op het aantal zoekopdrachten, twee besluiten tegelijk telden
    dubbel, en een zoekopdracht kon op `running` blijven hangen
  - De AI las de link als "verwerk alles" en bouwde alle punten zonder eerst te vragen welke ik wilde
- **Gecontroleerd met:** de nieuwe test voor twee besluiten tegelijk faalt zonder de lock (4 geteld in plaats van 3);
  pytest (249 groen), CI groen, gemerged door Joran
- **Tijd:** _invullen_ (de AI werkte ± 14 min)
- **Les:** _invullen_

### 2026-11-10 · #155 Pushen, op de nieuwe basis zetten en PR's maken · uitrol
- **Fase:** uitrol/monitoring
- **Indicator:** DEV 5 (voorstel)
- **Tool + model:** Claude Code (desktop-app) · Claude Opus 5.5
- **Context meegegeven:** de sessie tot nu toe, de branches op GitHub
- **Prompt:** "ik wil alles pushen kun je de backend en exa en zoekopdrachten pushen?", daarna "Yes, create PRs" en
  "Ja, Auto-fix aan"
- **Output:** het skelet, X-ray en Exa bleken al gemerged (#231, #232, #233). De drie nieuwe branches zijn op de
  nieuwe `prototype/iteration-2` gezet (zonder conflicten), opnieuw getest en gepusht · PR #240, #241 en #242 als stapel
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI:**
  - De AI zei tot dan toe dat pushen vanuit de sessie niet kon. Dat klopte op 06-11, maar `gh` was intussen ingelogd.
    Hij had het niet opnieuw geprobeerd
  - Hij werkte met oude gegevens van GitHub: lokaal leek de Exa-branch nog een force-push nodig te hebben, terwijl
    de PR al gemerged was. Dat bleek pas na het ophalen
  - Het eerste rebase-commando brak af door een fout in een hulpcommando. Er was niets veranderd; daarna opnieuw
  - Alleen de bovenste branch is lokaal getest. De twee onderste testte de CI per PR
- **Gecontroleerd met:** commits op GitHub vergeleken met lokaal, pytest (242 groen), CI groen op alle drie; review
  van Joran; #240 door mij gemerged, #241 en #242 door Joran
- **Tijd:** _invullen_ (de AI werkte ± 9 min)
- **Les:** _invullen_

### 2026-11-10 · #164 Export, foutenlog, exportlog en beheer · stap 5, deel 2
- **Fase:** code + test
- **Indicator:** DEV 3, DEV 4 (voorstel)
- **Tool + model:** Claude Code (desktop-app) · Claude Opus 5.5
- **Context meegegeven:** de sessie tot nu toe, `docs/backend-contract.md` (Levi), de exporttypes van Joran,
  de featurekaarten scherm 7 en 8
- **Prompt:** "Start deel 2"
- **Output:** export als JSON en als CSV (`;`, UTF-8 met BOM, bescherming tegen CSV-injectie), het exportlog, het
  foutenlog, `GET /admin/model-quality`, `/admin/errors` en `/admin/exports`, en `state` bij `/search-methods`.
  47 nieuwe tests · PR #242
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI:**
  - De aanpassing in de middleware brak de afhandeling van een onverwachte fout: na de nette 500 gooide hij de fout
    toch opnieuw. De eigen test ving dit; daarna hersteld
  - De AI bedacht zelf extra velden (`stateReason`, `source`, `format`) en een bewaartermijn van 180 dagen voor de
    logs. Hij meldde ze als keuze; de termijn is een aanname voor #165
- **Gecontroleerd met:** ruff, pytest (242 groen), `alembic check`, `state` live met de echte SearXNG, CI groen,
  review van Joran
- **Tijd:** _invullen_ (de AI werkte ± 29 min)
- **Les:** _invullen_

### 2026-11-10 · #164 #166 Zoekopdrachten, kandidaten, besluiten en opruimen · stap 5, deel 1
- **Fase:** code + test
- **Indicator:** DEV 3, DEV 4 (voorstel)
- **Tool + model:** Claude Code (desktop-app) · Claude Opus 5.5
- **Context meegegeven:** de sessie tot nu toe, het plan, `docs/backend-contract.md`, de types van Joran voor
  scherm 4 t/m 6
- **Prompt:** "Start stap 5"
- **Output:** `POST /searches` (202, daarna op de achtergrond), status per bron, kandidaten, besluiten (afwijzen
  verwijdert direct; tellen per week), samenvoegen op de profiellink, opruimen na de bewaartermijn en herstel na een
  herstart. 195 tests in totaal · PR #241
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI:**
  - Een eigen test verwachtte 5 kandidaten na het samenvoegen; het waren er 6. De test was fout, niet de code
  - De veldnaam `source` week af van de frontend. Dat kwam pas bij de review van Joran naar boven (zie hierboven)
  - Live vond de zoekopdracht niemand: DuckDuckGo en Bing blokkeerden. De keten is dus niet met echte resultaten gezien
- **Gecontroleerd met:** pytest (195 groen, 42 tegen PostgreSQL), de hele keten live met uvicorn (zonder
  resultaten), CI groen, review van Joran (goedgekeurd, met zes punten)
- **Tijd:** _invullen_ (de AI werkte ± 12 min)
- **Les:** _invullen_

### 2026-11-10 · #156 Inloggen en rechten · stap 4
- **Fase:** code + test
- **Indicator:** DEV 3, DEV 4 (voorstel)
- **Tool + model:** Claude Code (desktop-app) · Claude Opus 5.5
- **Context meegegeven:** de sessie tot nu toe, de taken van Levi (cookie, 401, 429, CSRF), het contract
  (endpoint 1–3 en 7), de featurekaart scherm 1
- **Prompt:** eerst de taken van Levi met de vraag "hoever zijn wij hiermee? kunnen wij hiermee verder?", daarna
  "Start inloggen"
- **Output:** `POST /auth/login`, `POST /auth/logout` en `GET /auth/me`; wachtwoorden met Argon2id; sessies in
  PostgreSQL (het token alleen als sha256); de cookie-instellingen; een rem op inlogpogingen (429); CSRF via een
  controle op de herkomst; rollen; `GET /api/v1/health` voor de beheerder; een CLI voor accounts · PR #240
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI:**
  - De testwachtwoorden waren zo lang en willekeurig dat gitleaks ze als geheim zou zien. Vervangen door een kort
    testwachtwoord
  - De AI week af van de eis "alleen JSON-POSTs" (CSRF) en koos een controle op de herkomst, omdat `POST /searches`
    een bestand stuurt. Hij legde dat voor in het contract
- **Gecontroleerd met:** pytest, live met uvicorn en curl (inloggen, cookie, CSRF, rollen), CI groen, review van
  Joran, door mij gemerged
- **Tijd:** _invullen_ (de AI werkte ± 12 min)
- **Les:** _invullen_

### 2026-11-06 · #167 Exa-bron · stap 3
- **Fase:** code + test
- **Indicator:** DEV 3, DEV 4 (voorstel)
- **Tool + model:** Claude Code (desktop-app) · Claude Opus 5.5
- **Context meegegeven:** de sessie tot nu toe, mijn script `exa_zoeken.py`, de documentatie van Exa (docs.exa.ai)
- **Prompt:** "Start stap 3"
- **Output:** de Exa-bron volgens `exa_zoeken.py`, standaard uit tot #165. De foutmeldingen volgen de documentatie
  van Exa; die wijkt af van het script (403, 402 en 503). 124 tests in totaal · PR #233
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI:** geen gevonden. Let op: de bron is niet live getest (Exa staat uit en kost tegoed), alleen
  met verzonnen antwoorden
- **Gecontroleerd met:** pytest (124 groen), de documentatie van Exa nagelezen, review van Joran
- **Tijd:** _invullen_ (de AI werkte ± 8 min)
- **Les:** _invullen_

### 2026-11-06 · #167 LinkedIn X-ray, gedeelde limiet en cache · stap 2
- **Fase:** code + test
- **Indicator:** DEV 3, DEV 4 (voorstel)
- **Tool + model:** Claude Code (desktop-app) · Claude Opus 5.5
- **Context meegegeven:** de sessie tot nu toe, mijn script `linkedin_zoeken.py` en de werkende SearXNG, de
  featurekaart backend-ai-bronnen
- **Prompt:** "Start stap 2"
- **Output:** één interface voor bronnen, LinkedIn X-ray via SearXNG (ook Brave en Serper), een gedeelde limiet per
  dienst, een cache in PostgreSQL en `GET /search-methods`. 99 tests in totaal · PR #232
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI:**
  - De HTTP-client logde elke URL met de zoektermen erin. Dat botst met "geen persoonsgegevens in logs". Zelf
    gevonden bij de live test; het logniveau is aangepast en er is een test bij gekomen
  - De melding bij een geblokkeerde zoekmachine koos de verkeerde reden. De volgorde is hersteld
  - Live gaf de bron 0 profielen: DuckDuckGo vroeg om een CAPTCHA en Bing negeert `site:`. Geen fout in de code,
    wel een open punt in het plan
- **Gecontroleerd met:** pytest (99 groen), live via de eigen SearXNG, review en merge door Levi
- **Tijd:** _invullen_ (de AI werkte ± 18 min)
- **Les:** _invullen_

### 2026-11-06 · #155 Backend-skelet en CI · stap 1
- **Fase:** code + test + uitrol/monitoring
- **Indicator:** DEV 3, DEV 5 (voorstel)
- **Tool + model:** Claude Code (desktop-app) · Claude Opus 5.5
- **Context meegegeven:** het goedgekeurde plan, `AGENTS.md`, `01-projectcontext.md`, de featurekaarten van de backend
- **Prompt:** "Akkoord, start"
- **Output:** het FastAPI-skelet (instellingen, problem+json, correlationId, JSON-logging, `/health`), PostgreSQL met
  Alembic, een lege `GET /searches`, Docker Compose met PostgreSQL en SearXNG, en de pipeline (ruff, pytest,
  pip-audit, gitleaks, Docker-build). 23 tests · PR #231
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI:**
  - In de logregel van een verzoek ontbrak `/api/v1` in de route. Zelf gevonden; elke router krijgt nu het hele pad
  - De tests gebruikten eerst `httpx`; dat gaf de waarschuwing dat het verouderd is. Overgestapt op `httpx2`
  - De uitleg om te starten was niet duidelijk genoeg: `docker compose up` gaf "no configuration file provided"
    (verkeerde map), `.env` ontbrak nog, en Docker had `sudo` nodig. De AI kon Docker zelf niet starten
  - `pip-audit -r` werkte lokaal niet; de controle is op de geïnstalleerde omgeving gedaan
- **Gecontroleerd met:** pytest (23 groen, ook tegen PostgreSQL 17), `/health` ok in Docker Compose (door mij
  gestart), review en merge door Levi
- **Tijd:** _invullen_ (de AI werkte ± 25 min)
- **Les:** _invullen_

### 2026-11-06 · #164 Plan voor de zoekbackend · eisen en ontwerp
- **Fase:** eisen + ontwerp
- **Indicator:** DEV 1, DEV 2 (voorstel)
- **Tool + model:** Claude Code (desktop-app) · Claude Opus 5.5
- **Context meegegeven:** mijn opdracht, mijn losse scrapers (zonder de waarden uit `.env`), de map `frontend/`,
  `AGENTS.md`, `01-projectcontext.md` en de featurekaarten
- **Prompt:** de opdracht "kandidaten-zoekbackend", zie
  [bijlage](bijlagen/2026-11-06-opdracht-zoekbackend.md)
- **Output:** een samenvatting per scraper, een lijst van wat de frontend van de API verwacht, en het plan
  `docs/plannen/issam-zoekbackend.md` met zeven besluiten en zeven stappen. De AI zag dat de werkmap op `develop`
  stond (de oude demo) en bouwde daarom vanaf `prototype/iteration-2`. Waar mijn opdracht en de teamafspraken elkaar
  tegenspraken (bijv. Nederlandse of Engelse namen in de code, scores wel of niet), legde hij dat voor als besluit
- **Overgenomen:** _invullen_ (het plan is op 06-11 goedgekeurd)
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI:** _invullen_ (de sessie kent er geen bij het plan)
- **Gecontroleerd met:** het plan gelezen en goedgekeurd; later door Joran en Levi gezien bij de PR's
- **Tijd:** _invullen_ (de AI werkte ± 13 min)
- **Les:** _invullen_
