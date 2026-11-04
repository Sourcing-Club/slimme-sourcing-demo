# AI-gebruikslog – Levi

Bewijs voor: DEV 1–6, FAD 6. Format: [07-ai-gebruikslog.md](../ai-workflow/07-ai-gebruikslog.md). Nieuwste bovenaan.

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
