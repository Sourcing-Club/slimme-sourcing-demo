# AI-gebruikslog – Levi

Bewijs voor: DEV 1–6, FAD 6. Format: [07-ai-gebruikslog.md](../ai-workflow/07-ai-gebruikslog.md). Nieuwste bovenaan.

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
