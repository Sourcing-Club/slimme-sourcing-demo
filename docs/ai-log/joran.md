# AI-gebruikslog – Joran

Bewijs voor: FAD 6, AIC 6. Format: [07-ai-gebruikslog.md](../ai-workflow/07-ai-gebruikslog.md). Nieuwste bovenaan.

### 2026-11-10 · #163 Scherm 7 Word-export (frontend-deel) · stap 3 (bouwen)
- **Fase:** code + test
- **Indicator:** FAD 2, FAD 3, FAD 6 (bewijs voor FAD 4)
- **Tool + model:** Claude (agent met toegang tot de repo) · Fable 5.2 · sessie: https://claude.ai/code/session_019EKcu49wqpPJSrUB2WSb4t
- **Context meegegeven:** AGENTS.md, 01-projectcontext, kaart scherm-7, plan `docs/plannen/joran-scherm-4-7.md` §5, `docs/backend-contract.md` (endpoint 10 van Levi), code van scherm 5
- **Prompt:** zelfde sessie als #160 ("rond al mijn missende taken voor deze sprint af")
- **Output:** branch `feat/163-word-export` (bovenop `feat/159-scherm-4-status`). `getExportData` + types, handler in de nep-backend, `features/export/` (`export-content.ts` = wat erin komt, `build-word-document.ts` = Word-bestand, `download.ts`, `ExportOverview.tsx`), de pagina, link vanaf scherm 5, 46 tests. Alleen mijn deel: het data-endpoint in de echte backend is van Issam.
- **Bibliotheek:** `docx` 9.15.3 (npm). Gecontroleerd door de AI: bestaat, MIT-licentie, laatste versie van 6-11-2026, werkt in de browser zonder externe dienst, 2 afhankelijkheden (`fflate`, `nanoid`). Groot (± 20 MB uitgepakt), daarom pas geladen bij de klik op downloaden. **Er is geen tweede bibliotheek vergeleken: de vergelijking uit het plan (P2) en de keuze moet ik nog zelf doen en hier opschrijven.** `fflate` staat als dev-afhankelijkheid erbij om in de tests het .docx-bestand uit te pakken.
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI:** de AI zette eerst letterlijke onzichtbare tekens (U+FFFE, U+FFFF) in de broncode in plaats van `￾`; de AI vond dat zelf bij het expres kapotmaken en herstelde het. _Aanvullen na eigen review._
- **Keuzes van de AI die ik moet nakijken:** (1) het overzicht komt uit de kandidatenlijst en `GET /export` wordt pas bij de klik aangeroepen, omdat de backend elke aanroep als export vastlegt (endpoint 10); (2) **de keuze "namen en links meenemen" staat erin, standaard uit, maar de vraag of dat mag (Theo / privacy officer) is nog open**: mag het niet, dan moet het vinkje eruit; (3) geanonimiseerd = naam vervangen door "[naam]" (ook in AI-tekst) en geen links; functie en land staan er nog wel in en kunnen samen iemand herkenbaar maken; (4) links staan als tekst in het bestand, niet klikbaar; (5) bestandsnaam = vacature + datum.
- **Browsercontrole door de AI (geldt voor scherm 4 t/m 7):** de hele route doorlopen in headless Chrome met de nep-backend (`dev:mock`): inloggen → status → beoordelen (goedkeuren, afwijzen) → details → export → download. axe (WCAG 2.2 AA) gaf 1 fout op scherm 6 (bronlinks te klein om aan te tikken, `target-size`); hersteld, daarna 0 fouten op alle vier de schermen. Geen horizontale scroll op 320 px. Het gedownloade .docx is met LibreOffice geopend en gelezen. Dit vervangt mijn eigen controle niet.
- **Niet gedaan:** downloaden in Edge proberen en het bestand in Word zelf openen (acceptatiecriterium); handmatig met het toetsenbord en een schermlezer door de schermen. AOE H7 en issue #163 bijwerken met het besluit van 27-10.
- **Gecontroleerd met:** typecheck, lint, 291 tests en build groen (door de AI gedraaid); het gemaakte .docx wordt in de tests uitgepakt en als XML gelezen. 13 keer de code expres kapotgemaakt (niet-goedgekeurde kandidaat erin, naam in geanonimiseerd bestand, links in geanonimiseerd bestand, onveilige link, AI-markering weg, stuurtekens, standaard met namen, leeg bestand, bestandsnaam): elke breuk liet tests falen. _Nog zelf doen: zie "Niet gedaan", en de code regel voor regel lezen._
- **Tijd:** _invullen_
- **Les:** _invullen_

### 2026-11-10 · #159 Scherm 4 status en resultaten · stap 3 (bouwen)
- **Fase:** code + test
- **Indicator:** FAD 2, FAD 3, FAD 6
- **Tool + model:** Claude (agent met toegang tot de repo) · Fable 5.2 · sessie: https://claude.ai/code/session_019EKcu49wqpPJSrUB2WSb4t
- **Context meegegeven:** AGENTS.md, 01-projectcontext, kaart scherm-4, plan `docs/plannen/joran-scherm-4-7.md` §2, scherm 2 van Levi (zelfde manier van pollen), plan zoekbackend van Issam
- **Prompt:** zelfde sessie als #160 ("rond al mijn missende taken voor deze sprint af")
- **Output:** branch `feat/159-scherm-4-status` (bovenop `feat/161-scherm-6-kandidaat`). `getSearch` + types `Search` en `SourceProgress`, nep-backend die een lopende zoekopdracht per poll een stap verder zet, `features/search-status/` (`useSearchStatus`, `SearchStatus`, `SourceStatusList`, `status-text`), de pagina, 23 tests.
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI:** (1) taalfout "1 van de 2 bronnen zijn klaar" (moet "is"); de AI zag het zelf en verbeterde het. (2) De eerste versie van de 404-melding gooide de `detail` van de backend weg bij andere fouten; verbeterd. (3) Een expres ingebouwde fout (pollen elke 0,5 s) liet eerst geen test falen, omdat de test dezelfde constante gebruikte; test aangevuld met de grens 2–3 s uit de kaart. _Aanvullen na eigen review._
- **Keuzes van de AI die ik moet nakijken:** (1) de knop "Kandidaten beoordelen" komt pas als de zoekopdracht klaar is (niet tijdens het zoeken); (2) na een mislukte poll stopt het pollen tot de recruiter op "Opnieuw proberen" klikt, net als op scherm 2; (3) een bron heeft `methodId` + `name` van de backend; (4) status per bron als lijst, niet als tabel (past op 320 px).
- **Niet gedaan:** "zoekopdracht klaar ≤ 5 min: meten en noteren voor het testverslag" kan pas met de echte backend (#164, #167).
- **Gecontroleerd met:** typecheck, lint en 245 tests groen (door de AI gedraaid). 7 keer de code expres kapotgemaakt (altijd pollen, doorpollen na een fout, te snel pollen, waarschuwing weg, knop te vroeg, aria-live weg, aantal per bron weg): elke breuk liet tests falen. _Nog zelf doen: code lezen, met een schermlezer luisteren of de voortgang goed wordt voorgelezen, in de browser bekijken._
- **Tijd:** _invullen_
- **Les:** _invullen_

### 2026-11-10 · #161 Scherm 6 kandidaatdetails · stap 3 (bouwen)
- **Fase:** code + test
- **Indicator:** FAD 1, FAD 2, FAD 6 (bewijs voor FAD 4)
- **Tool + model:** Claude (agent met toegang tot de repo) · Fable 5.2 · sessie: https://claude.ai/code/session_019EKcu49wqpPJSrUB2WSb4t
- **Context meegegeven:** AGENTS.md, 01-projectcontext, kaart scherm-6, plan `docs/plannen/joran-scherm-4-7.md` §4, code van scherm 5
- **Prompt:** zelfde sessie als #160 ("rond al mijn missende taken voor deze sprint af")
- **Output:** branch `feat/161-scherm-6-kandidaat` (bovenop `feat/160-scherm-5-beoordelen`). `getCandidate` + handler in de nep-backend, `features/candidate/CandidateDetail.tsx`, de pagina, 14 tests. Beslisknoppen, eisen en score komen van scherm 5 (niet dubbel gebouwd).
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI:** de AI liet in een test eerst een regel staan die niets deed (een lijst opzoeken en weggooien); de AI haalde die zelf weer weg. _Aanvullen na eigen review._
- **Keuzes van de AI die ik moet nakijken:** (1) na afwijzen ga je terug naar de lijst, na goedkeuren blijf je op het scherm; (2) het mailvoorstel staat alleen op scherm 5, niet hier; (3) de naam van de kandidaat is de h1 van de pagina.
- **Gecontroleerd met:** typecheck, lint en 222 tests groen (door de AI gedraaid). 6 keer de code expres kapotgemaakt (AI-label weg, bronlink zonder controle, niet terug na afwijzen, 404 niet herkend, kopniveau, profieltekst als HTML): elke breuk liet tests falen. _Nog zelf doen: code lezen, in de browser bekijken, vragen of een recruiter begrijpt waarom de kandidaat is voorgesteld (testplan)._
- **Tijd:** _invullen_
- **Les:** _invullen_

### 2026-11-10 · #160 Scherm 5 kandidaten beoordelen · stap 3 (bouwen, opnieuw op de datalaag van Levi)
- **Fase:** code + test
- **Indicator:** FAD 2, FAD 3, FAD 6 (bewijs voor FAD 4)
- **Tool + model:** Claude (agent met toegang tot de repo) · Fable 5.2 · sessie: https://claude.ai/code/session_019EKcu49wqpPJSrUB2WSb4t
- **Context meegegeven:** AGENTS.md, 01-projectcontext, kaart scherm-5, plan `docs/plannen/joran-scherm-4-7.md`, `docs/backend-contract.md`, plan zoekbackend van Issam, mijn oude branch `feat/160-beoordelen` (PR #223, niet gemerged)
- **Prompt:** "Rond al mijn missende taken voor deze sprint af, zet de repo lokaal goed en rond niets van een ander af."
- **Output:** branch `feat/160-scherm-5-beoordelen` vanaf `prototype/iteration-2`. Scherm 5 uit PR #223 opnieuw gebouwd op de huidige datalaag: types, endpoints en query-keys voor kandidaten erbij in `api/`, 9 verzonnen kandidaten en 2 handlers in `mocks/`, `features/review/` (lijst, kaart, eisen, beslisknoppen, mailvoorstel, `useDecision`), 45 tests.
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI:** de AI schreef eerst een test die alleen de testdata controleerde ("mail noemt de bron") en niets van de code; de AI haalde die zelf weer weg. De AI zette ook eerst alle types voor scherm 4 t/m 7 in één keer in `api/types.ts` en bracht dat daarna terug tot wat scherm 5 gebruikt. _Aanvullen na eigen review._
- **Keuzes van de AI die ik moet nakijken:** (1) AI-velden van een kandidaat mogen `null` zijn, omdat de zoekbackend ze voorlopig leeg laat (plan Issam, besluit 1); (2) bron bij een kandidaat verwijst naar het `id` van de zoekmethode (advies Levi in het contract); (3) de matchscore krijgt ook een AI-label; (4) afwijzen is 1 klik en niet terug te draaien (de backend verwijdert de kandidaat).
- **Gecontroleerd met:** typecheck, lint, 208 tests en build groen (door de AI gedraaid). 9 keer de code expres kapotgemaakt (terugdraaien bij een fout, afgewezen kandidaat weg, verkeerd besluit, AI-labels weg, bronlink zonder controle, sortering, filter): elke breuk liet tests falen. _Nog zelf doen: code regel voor regel lezen, zelf kapotmaken, in de browser bekijken (toetsenbord, 320 px), review door een teamgenoot._
- **Tijd:** _invullen_
- **Les:** _invullen_

### 2026-10-27 · #154 Datalaag (stap 1 van het plan scherm 4–7)
- **Fase:** code + test
- **Indicator:** FAD 2, FAD 3 (koppeling backend + state), FAD 5 (tests), FAD 6
- **Tool + model:** Claude (agent met toegang tot de repo) · Opus 5.5
- **Context meegegeven:** AGENTS.md, 01-projectcontext (§5 API, §6 data), featurekaarten 4–7, `docs/plannen/joran-scherm-4-7.md`, 05-testen-met-ai, code van PR #195
- **Prompt:** "Kan je nu ook verder op iteratie 2" → plan goedgekeurd, besluit: Joran bouwt de datalaag, nu tijdelijke types
- **Output:** branch `feat/154-datalaag`: TanStack Query (provider + QueryClient), API-client met problem+json/`correlationId`, endpoints, tijdelijke types (aanname), query-keys, MSW-nep-backend met 9 fictieve kandidaten (XSS, prompt-injectie, onveilige links, privéprofiel, dubbele naam), `dev:mock`, doorgeefluik `/api/v1` → backend voor docker compose. 37 nieuwe tests (71 totaal)
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI (zelf gevonden door testen):**
  - Afgebroken verzoek werd als "Geen verbinding" gemeld: `instanceof DOMException` werkt niet in elke omgeving → gecontroleerd op `signal.aborted`/naam
  - MSW 3 heeft `onUnhandledRequest` hernoemd naar `onUnhandledFrame`; de oude optie werd stil genegeerd, waardoor verzoeken zonder handler niet opvielen
  - `msw/browser` brak de productie-build (bestaat niet op de server) → laden met `next/dynamic` + `ssr: false`
  - In dev startte React de mock-worker twee keer → starten idempotent gemaakt
  - Ongeldig pad in het doorgeefluik gaf "backend niet ingesteld" (503) i.p.v. 404
  - Nep-test verwijderd: "verzoek zonder handler faalt" slaagde ook als de controle uit stond
- **Gecontroleerd met:** typecheck, lint, build groen. Code expres kapot gemaakt op 9 plekken (export zonder filter, afgewezen niet verwijderen, correlationId negeren, abort, retry bij 4xx, besluit automatisch opnieuw, padcontrole weg, cookie niet doorsturen, onbekende verzoeken toestaan) → 8 van 9 vingen de tests; de 9e was de nep-test. Rooktest in Chromium: MSW antwoordt in `dev:mock`; doorgeefluik met nep-backend stuurt cookie en `Set-Cookie` door. _Eigen review: invullen_
- **Tijd:** _invullen_
- **Les:** _invullen_

### 2026-10-27 · #154 Basis beoordelen (fase A3) + plan scherm 4–7
- **Fase:** code + test (basis), ontwerp (plan)
- **Indicator:** FAD 2, FAD 4 (XSS), FAD 5 (tests), FAD 6
- **Tool + model:** Claude (agent met toegang tot de repo) · Opus 5.5
- **Context meegegeven:** AGENTS.md, 01-projectcontext, featurekaarten 4–7, het skelet van Levi (`setup/frontend-skelet`)
- **Prompt:** "Levi heeft aanpassingen gedaan, kan ik nu verder met mijn dingen?" → "Doe wat je kan voor mij"
- **Output:** PR #195 (draft): Vitest-opzet, `SafeText`, `SourceLink` + `lib/safe-url`, `AiLabel` uitgewerkt, `AiText`, lege pagina's 5/6/7, 34 tests. Plan `docs/plannen/joran-scherm-4-7.md`. PR #193 en #194 geopend voor eerdere doc-branches.
- **Overgenomen:** alle code en de 34 tests zoals de AI ze maakte; het plan voor scherm 4–7 met de volgorde uit §6.
- **Aangepast:** niets in de code. Wel twee besluiten genomen (27-10): ik bouw de datalaag zelf in plaats van Levi (`feat/154-datalaag`, PR #197), en de types voor kandidaten zijn tijdelijk een aanname tot de OpenAPI-spec van Issam er is (#164).
- **Afgewezen:** niets.
- **Fouten van de AI:** Vitest 5 botste met `@types/node@^20` → AI zette het op `^22` (wijziging in Levi's bestand, afstemmen). NL Design System-pakketten braken in Vitest door CSS-imports → opgelost met `server.deps.inline`. AI zette eerst een @-vermelding in de PR-tekst die naar een verkeerde GitHub-gebruiker kon gaan; zelf gezien en weggehaald.
- **Gecontroleerd met:** typecheck, lint, build groen; tests gecontroleerd door de code expres kapot te maken (HTML tonen, http/javascript-links, AI-label weg, `rel` weg) → elke breuk liet tests falen. Extra controle door de AI (27-10): axe op de nieuwe componenten en op scherm 5/6/7 zonder fouten, toetsenbordfocus zichtbaar, geen horizontale scroll op 320 px.
- **Tijd:** ± 1,5 uur (bouwen en plan ± 1 uur, nakijken en PR afmaken ± 30 min). Zonder AI had de basis met tests mij naar schatting een dag gekost.
- **Les:** De AI werkt snel, maar pakt soms dingen buiten zijn taak: hij veranderde zonder te vragen `@types/node` in Levi's `package.json`. Voortaan zeg ik vooraf welke bestanden de AI mag aanpassen en stem ik gedeelde bestanden eerst af. Ook: groene tests zeggen pas iets als je de code expres kapotmaakt en ziet dat ze falen; dat doe ik bij elke PR.

### 2026-10-27 · Iteratie 2 · AI-workflow opzetten
- **Fase:** ontwerp (werkwijze)
- **Indicator:** FAD 6 (input AIC 6)
- **Tool + model:** Claude (agent met toegang tot de GitHub-repo en issues) · Opus 5.5
- **Context meegegeven:** issues #152–#192 en oude kaarten (bewijs-reacties), projectdocs (opdracht, leeruitkomsten, scraping-demo), README en code van de demo
- **Prompt:** "Zet in iteratie 2 een AI-workflow vast in md-files, met de context van het hele project en de issues. Eerst één opzet genereren, daarna de pagina's specifiek bouwen en verbeteren, zodat iedereen zijn leeruitkomst haalt." + "Haal de huidige code uit iteratie 2 weg, het moet volledig opnieuw."
- **Output:** `AGENTS.md`, `CLAUDE.md`, `docs/ai-workflow/` (context, werkwijze, fase A, 12 featurekaarten, review, testen, prompts, log, leeruitkomsten), logbestanden, PR-sjabloon. Oude democode verwijderd van deze branch (staat nog op `prototype/iteration-1`).
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI:** _invullen na review met team (bijv. aannames: scherm 7 = export, exacte API-routes)_
- **Gecontroleerd met:** _review door Levi en Issam_
- **Tijd:** _invullen_
- **Les:** _invullen_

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
