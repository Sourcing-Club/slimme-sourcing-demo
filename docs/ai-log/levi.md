# AI-gebruikslog – Levi

Bewijs voor: DEV 1–6, FAD 6. Format: [07-ai-gebruikslog.md](../ai-workflow/07-ai-gebruikslog.md). Nieuwste bovenaan.

### 2026-11-04 · #162 Scherm 8: beheer uitbreiden + API-contract voor de backend · stap 3 (bouwen)
- **Fase:** code + test (+ afstemming backend)
- **Indicator:** DEV 3 (coderen met AI), FAD 2 (scherm + componenten), FAD 3 (koppeling backend + state), DVO 1 (kwaliteitscriteria: norm matchkwaliteit > 70% zichtbaar gemaakt)
- **Tool + model:** Claude Code · Opus 5.5
- **Context meegegeven:** vorige sessie, wireframe scherm 8 (statuskaarten, laatste fouten, goedgekeurd per week), branch `scherm/overzicht-zoekopdrachten` (zoekmethoden), plan en branch van Joran (`feat/160-beoordelen`: `decision`, `score`), projectcontext §5 en §8
- **Prompt:** scherm/overzicht-zoekopdrachten erin mergen; zoekmethoden op beheer uit dezelfde plek als scherm 3; rest van de wireframe erbij (goedgekeurd per week, matchscore, laatste fouten); log van wie een kandidatenlijst exporteert (AVG); voor alles wat nu nep is een duidelijk bericht en documentatie voor Issam
- **Output:** merge-commit. `GET /search-methods` heeft nu `state`; beheer gebruikt dezelfde functie en query-key als scherm 3. Nieuwe blokken: modeldrift (staafdiagram met normlijn + tabel met matchscore en model, waarschuwing bij daling en modelwissel), laatste fouten, exports. `docs/backend-contract.md` met alle 10 endpoints, voorbeeld-JSON, wat de backend moet bijhouden en een bericht voor Issam. Projectcontext §5 bijgewerkt. 148 tests (19 nieuw na de merge)
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI (zelf gevonden door testen):**
  - Eerste versie zette fouten en modeldrift naast elkaar (zoals de wireframe). In de browser was de tabel met 5 kolommen te krap (kolom "Model" viel weg) → blokken onder elkaar
  - Percentages boven de staven liepen door de normlijn heen → label krijgt de achtergrondkleur van de pagina (`Canvas`)
  - Op 320 px braken "wk 42", tijden en de modelnaam af over meerdere regels (rijen van 97 px) → `nowrap` op week, tijd en `<code>`; de tabel schuift nu in zijn eigen vak
  - Test gebruikte `getAllByRole` met een regex; dat kan niet → cellen via `row.children`
- **Gecontroleerd met:** lint, typecheck, build groen. Code expres kapot gemaakt op 13 plekken (eigen cache voor zoekmethoden, samenvatting bij fout, knop ververst alleen systeem, oude status na mislukte herhaling, norm 70% telt als gehaald, niet afronden, 0 beoordeeld = 0%, tijdzone UTC, weeknummer met voorloopnul, geen modelwissel, waarschuwing altijd, geen "onder de norm", lege exportlijst) → alle 13 gevangen. Kleuren grafiek met de dataviz-validator: contrast ≥ 3:1 en kleurenblind-verschil ΔE 25,7. Rooktest in browser (productie-build met mock, poort 3002): alle blokken, 320 px zonder horizontaal scrollen van de pagina. _Eigen review: invullen_
- **Tijd:** _invullen_
- **Les:** _invullen_

### 2026-11-04 · #162 Scherm 8: beheer · stap 3 (bouwen)
- **Fase:** code + test
- **Indicator:** DEV 3 (coderen met AI), FAD 2 (scherm + componenten), FAD 3 (koppeling backend + state)
- **Tool + model:** Claude Code · Opus 5.5
- **Context meegegeven:** AGENTS.md, 01-projectcontext, featurekaart scherm-8-beheer en monitoring-health, AOE (§2.1 rol beheerder, user story "zien of de oplossing draait", §6.1, wireframe Bijlage A scherm 8), testplan, leeruitkomsten, issuetekst #162
- **Prompt:** "Maak alleen de taken voor Levi" bij #162: beheerscherm bouwen. Code niet te uitgebreid, geen dingen die niet gevraagd zijn, wel suggesties voor wat kritisch mist
- **Output:** branch `scherm/beheer`. Alleen voor de rol beheerder (`AdminGuard` binnen `AuthGuard`), link "Beheer" in de kop alleen voor de beheerder. Scherm in `features/admin/`: per onderdeel (API, database, AI-model, bronnen) een NL Design System-`Card` met "Werkt"/"Storing" uit `GET /health` via `useQuery`, samenvatting bovenaan (live region), knop "Opnieuw controleren". Nep-backend met één bron in storing. 11 nieuwe tests (84 totaal). Bewust niet gebouwd (staat niet in de AOE of hoort in Grafana): gebruikersbeheer, bewaartermijnen, laatste fouten, modeldrift-grafiek
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI (zelf gevonden door testen):**
  - De test "bij elk bezoek opnieuw controleren" testte niets: de test-QueryClient heeft al `staleTime` 0. Gevonden door de code kapot te maken (`staleTime: 0` weg → test bleef groen) → test draait nu met de echte QueryClient (30 s cache)
  - In de browser: statusstippen bijna onzichtbaar (token `status-badge-…-background-color` is een lichte tint), kaarten vulden hun kolom niet, en kop, samenvatting en kaarten plakten tegen elkaar (NLDS-koppen hebben geen marge). Tests vingen dit niet → andere tokens (`alert-icon-ok/error-color`) en een grid met ruimte
- **Gecontroleerd met:** lint, typecheck, build, `npm audit` (high) groen. Code expres kapot gemaakt op 8 plekken (guard altijd open, link voor iedereen, storing niet in samenvatting, labels omgedraaid, oude status na mislukte herhaling, geen live region, cache van 30 s, knop doet niets) → alle 8 gevangen (na de fix hierboven). Rooktest in browser met `dev:mock`: recruiter ziet geen link en krijgt "geen toegang" op `/admin`, beheerder ziet link en status, Enter op "Opnieuw controleren" ververst de tijd en de focus blijft op de knop, 320 px zonder horizontaal scrollen. _Eigen review: invullen_
- **Tijd:** _invullen_
- **Les:** _invullen_

### 2026-11-03 · #157 Scherm 2: overzicht zoekopdrachten · stap 3 (bouwen)
- **Fase:** code + test
- **Indicator:** DEV 3 (coderen met AI), FAD 2 (scherm + componenten), FAD 3 (koppeling backend + state)
- **Tool + model:** Claude Code · Opus 5.5
- **Context meegegeven:** AGENTS.md, 01-projectcontext, featurekaart scherm-2-overzicht, AOE (§5.1–5.2, wireframe Bijlage A scherm 2), testplan, leeruitkomsten, plan van Joran voor scherm 4 (zelfde statusnamen), issuetekst #157
- **Prompt:** "Maak alleen de taken voor Levi" bij #157: scherm bouwen en koppelen aan `GET /searches`. Code niet te uitgebreid, leesbaar
- **Output:** branch `scherm/overzicht-zoekopdrachten`. Tabel in `features/search-overview/` met NL Design System-`Table`: vacature (link naar scherm 4), status, kandidaten, datum, "nog X dagen bewaard". Data via `useQuery` op `GET /searches` met laad-, leeg- en foutstatus. Gedeeld component `StatusLabel` (ook voor scherm 4). Nep-backend met 3 zoekopdrachten. 13 nieuwe tests (86 totaal)
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI (zelf gevonden door testen):**
  - `scope="row"` op de NLDS-`TableHeaderCell` kwam niet in de HTML: het component haalt `scope` uit de props en zet hem niet op de `<th>`. De test op rijkoppen ving dit → gewone `<th scope="row">` met de NLDS-classes, en een notitie in de README
  - Op 320 px liep de kop "Mijn zoekopdrachten" buiten het scherm (horizontaal scrollen). Tests vingen dit niet; pas gezien in de browser → woorden in de paginatitel breken nu af
- **Gecontroleerd met:** lint, typecheck, build, `npm audit` (high) groen. Code expres kapot gemaakt op 9 plekken (afronding dagen, ondergrens 0, tijdzone, lege lijst, foutstatus, rijkop, aantal bij bezig/fout, link, statustekst) → alle 9 gevangen (tijdzone alleen in UTC, zoals in de pipeline). Rooktest in browser met `dev:mock`: inloggen → overzicht, link naar scherm 4, knop naar scherm 3, toetsenbord (tabel scrollbaar met Tab), 320 px zonder horizontaal scrollen van de pagina. _Eigen review: invullen_
- **Tijd:** _invullen_
- **Les:** _invullen_

### 2026-11-03 · #158 Scherm 3: vacature invoeren · stap 3 (bouwen)
- **Fase:** code + test
- **Indicator:** DEV 3 (coderen met AI), FAD 2 (scherm + componenten), FAD 3 (koppeling backend + state)
- **Tool + model:** Claude Code · Opus 5.5
- **Context meegegeven:** AGENTS.md, 01-projectcontext, featurekaart scherm-3-vacature, AOE (§3.2, §5.1–5.2, wireframe Bijlage A scherm 3), testplan, leeruitkomsten, issuetekst #158 (invoer tekst/link/bestand, regio NL of EU, zoekmethoden dynamisch uit de backend)
- **Prompt:** "Maak alleen de taken voor Levi" bij #158: scherm bouwen en koppelen aan de backend, keuze Nederland of hele EU. Code niet te uitgebreid, leesbaar
- **Output:** branch `scherm/vacature-invoeren`. Formulier in `features/new-search/` met NL Design System-velden: vacature als tekst, link (`https:`) of bestand (pdf/docx, max. 5 MB), zoekgebied NL/EU, zoekmethoden via `useQuery` op `GET /search-methods`. Starten met `useMutation` op `POST /searches` (multipart) → 202 + id → scherm 4. `apiFetch` kan nu ook `FormData` sturen. Nep-backend uitgebreid. 27 nieuwe tests (100 totaal)
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI (zelf gevonden door testen):**
  - Na een zoekopdracht starten en terugkomen op `/searches/new` stond de knop nog op "Bezig met starten…" en stond de oude vacature er nog. Oorzaak: Next 16 (`cacheComponents`) bewaart de pagina met React `<Activity>`. Tests vingen dit niet; pas gezien in de browser → opgelost (formulier leeg bij weggaan) + regressietest met `<Activity>`
  - Extra controle `if (isStarting) return` tegen dubbel klikken bleek overbodig (kapotmaak-test bleef groen; de uitgeschakelde knop doet het al) → weggehaald
  - Vaste privacywaarschuwing kreeg `role="alert"` van de NLDS-`Alert` (schermlezer roept hem direct om) → `role="note"`
  - Een bestand uit jsdom komt niet heel door de `fetch` van Node (alleen in tests). Daarom wordt het bestand direct uit het `<input>` gelezen en is de opbouw van de multipart-velden apart getest; in de browser gecontroleerd dat het bestand goed meegaat
- **Gecontroleerd met:** lint, typecheck, build, `npm audit` (high) groen. Code expres kapot gemaakt op 8 plekken (geen knop uit, knop weer aan na succes, geen focus, regiofout niet gekoppeld, https-check weg, bestandstype-check weg, niet leegmaken bij weggaan, dubbele guard) → 7 gevangen, 1 bleek overbodige code. Rooktest in browser met `dev:mock`: foutmeldingen + focus, tekst en bestand versturen (multipart met bestand), door naar scherm 4, terugkomen geeft leeg formulier, 320 px zonder horizontaal scrollen. _Eigen review: invullen_
- **Tijd:** _invullen_
- **Les:** _invullen_

### 2026-10-28 · #156 Inloggen bouwen (frontend) · stap 3 (bouwen)
- **Fase:** code + test
- **Indicator:** DEV 3 (coderen met AI), FAD 2 (scherm + componenten), FAD 3 (koppeling backend + state)
- **Tool + model:** Claude Code · Opus 5.5
- **Context meegegeven:** AGENTS.md, 01-projectcontext, featurekaart scherm-1-inloggen, AOE (§4, §5.1–5.2), testplan, leeruitkomsten, code van `feat/154-datalaag` (Joran)
- **Prompt:** "Maak alleen de taken voor Levi" bij #156: loginscherm, afgeschermde pagina's, ingelogde gebruiker in Zustand. Code niet te uitgebreid, leesbaar
- **Output:** branch `auth/frontend-login` (bovenop `feat/154-datalaag` voor `apiFetch`, TanStack Query en MSW). Loginscherm met NL Design System-velden, Zustand-store, `AuthGuard` op `/searches` en `/admin`, uitlogknop in de kop, 401 → terug naar login, auth-endpoints in de nep-backend. 14 nieuwe tests (93 totaal)
- **Overgenomen:** _invullen_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI (zelf gevonden door testen):**
  - Eindeloze lus: bij een 401 gooide de QueryClient de sessiecontrole weg, waarna `AuthGuard` die opnieuw opvroeg → weer 401 → enz. Geen doorsturen naar login. Tests vingen dit niet, want die gebruikten een test-QueryClient zonder de 401-afhandeling. Pas gezien in de browser → opgelost + regressietest met de echte QueryClient
  - MSW (`dev:mock`) werkt niet in de ingebouwde browser van de Claude-app (service workers geblokkeerd) → rooktest gedaan met een kleine nep-backend achter het doorgeefluik, met een echte HTTPOnly-cookie
- **Gecontroleerd met:** typecheck, lint, build, `npm audit` groen. Code expres kapot gemaakt op 8 plekken (guard toont altijd pagina, geen doorsturen, backendtekst bij 401, geen focus op fout veld, cache niet gewist bij uitloggen, uitloggen ook bij fout, 401 vergeet gebruiker niet, sessielus) → alle 8 gevangen. Rooktest in browser: doorsturen, foutmeldingen, inloggen, herladen (cookie niet zichtbaar voor JS, localStorage leeg), uitloggen, 320 px zonder horizontaal scrollen. _Eigen review: invullen_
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
