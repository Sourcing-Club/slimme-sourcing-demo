# AI-gebruikslog – Joran

Bewijs voor: FAD 6, AIC 6. Format: [07-ai-gebruikslog.md](../ai-workflow/07-ai-gebruikslog.md). Nieuwste bovenaan.

### 2026-11-03 · #160 Scherm 5 beoordelen · stap 3 (bouwen)
- **Fase:** code + test
- **Indicator:** FAD 1, FAD 2, FAD 3, FAD 4 (XSS), FAD 5 (tests), FAD 6
- **Tool + model:** Claude (agent met toegang tot de repo en de GitHub-issues) · Sonnet 5
- **Context meegegeven:** AGENTS.md, 01-projectcontext, featurekaart `scherm-5-beoordelen`, `docs/plannen/joran-scherm-4-7.md` §3, de datalaag en gedeelde componenten uit Levi's PR #205 (`auth/frontend-login`, nog niet gemerged), `mocks/data.ts`
- **Prompt:** "frontend die ik eerst deed was afgewezen omdat er te veel aannames gemaakt zijn, zorg dat je dit nu op de goede manier doet, kijk naar de GitHub-issues." Na onderzoek (zie logregel #208 hieronder) bleek Levi's PR #205 de datalaag al te bevatten; Joran bevestigde: Levi heeft de (mock)datalaag, Issam bouwt de echte backend, Joran bouwt daar later op voort. Op basis daarvan: scherm 5 bouwen op `auth/frontend-login`, niet de datalaag opnieuw.
- **Output:** branch `feat/160-beoordelen` (basis: `auth/frontend-login`): `features/review/CandidateList.tsx`, `CandidateCard.tsx`, `RequirementList.tsx`, `DecisionButtons.tsx`, `useDecision.ts`, `MailDraft.tsx`; `app/searches/[id]/review/page.tsx` ingevuld. 26 nieuwe tests (121 totaal in de frontend). PR #<in te vullen na openen>
- **Overgenomen:** _invullen (door Joran na eigen review)_
- **Aangepast:** _invullen (wat en waarom)_
- **Afgewezen:** _invullen_
- **Fouten van de AI:** na het wisselen naar `feat/160-beoordelen` draaide `npm install` eerst nog op de oude `package.json` (van `prototype/iteration-2`, zonder TanStack Query/MSW/Zustand) omdat de installatie vóór het wisselen van branch was gestart → opnieuw `npm install` op de juiste branch gedraaid, daarna typecheck schoon.
- **Gecontroleerd met:** typecheck, lint en tests groen (121 tests, 20 bestanden). Twee sabotagecontroles: (1) AI-label uit `CandidateCard` gehaald → de test "AI-label aanwezig" ving dit (5 → 4 labels), teruggedraaid; (2) het terugdraaien (`onError`) in `useDecision` uitgezet → de test "fout bij opslaan" ving dit (decision bleef "approved" i.p.v. terug naar "open"), teruggedraaid. _Eigen review/axe/toetsenbord: invullen door Joran_
- **Tijd:** _invullen (Joran: eigen inschatting; zonder AI geschat op minstens een halve dag voor deze 6 componenten + 26 tests)_
- **Les:** _invullen_

### 2026-11-03 · #208 AI laten verantwoorden: waarom PR #197 niet gemerged (AIC 2 / FAD 6)
- **Fase:** review
- **Indicator:** AIC 2, FAD 6
- **Tool + model:** Claude (agent met toegang tot de repo en de GitHub-issues) · Sonnet 5
- **Context meegegeven:** volledige diff van PR #197 (29 bestanden, 2330 regels), de review van Levi op #197 ("Deze changes zijn nog niet nodig en hebben te veel aannames"), PR #205 (Levi, open sinds 28-10, nog niet gereviewd), `docs/plannen/joran-scherm-4-7.md`, `AGENTS.md`, issues #206 en #208
- **Prompt:** issue #208 — vraag de AI (dezelfde sessie/tool) zelf te verantwoorden welke aannames zijn gemaakt, waarom deze opzet, en wat het risico was waardoor PR #197 is afgewezen
- **Output (zelfreflectie van de AI):**
  - **Welke aannames:** (1) de hele datalaag voor schermen 4–7 ineens in één PR (29 bestanden), in plaats van in kleine stappen (AGENTS.md §2.2 "Klein bouwen"). (2) Een zelfbedachte Next.js-proxyroute (`app/api/v1/[...path]/route.ts` + `lib/backend-url.ts`) om de browser via de Next.js-server naar de backend te laten praten — dit patroon staat nergens in het goedgekeurde plan, dus is een niet-afgestemde aanname over architectuur. (3) Gedeelde bestanden aangeraakt (`package.json`, `eslint.config.mjs`, `vitest.setup.ts`, `frontend/README.md`) zonder dat vooraf af te stemmen.
  - **Waarom deze opzet:** het patroon "datalaag + nep-backend in één keer compleet" is technisch samenhangend (TanStack Query, client, types en MSW horen bij elkaar), maar dat ging voorbij aan de regel dat één onderdeel per keer gebouwd én gereviewd wordt.
  - **Risico waardoor afgewezen:** Levi bouwde op hetzelfde moment, in zijn PR #205 (geopend 28-10, één dag na het sluiten van #197), zelf exact dezelfde bestanden als onderdeel van het inlogscherm. Levi's "nog niet nodig" wijst daarom waarschijnlijk vooral op dubbel werk, niet alleen op de aannames zelf: twee mensen bouwden onafhankelijk dezelfde datalaag, met kans op afwijkende keuzes die later samengevoegd moeten worden.
  - **Vervolg:** issue #206 (vervolg op #197) vroeg Joran om de datalaag opnieuw te bouwen, zonder dat te verrekenen met #205 — dat zou dezelfde fout een derde keer herhaald hebben. Dit is aan Joran gemeld; hij bevestigde dat Levi's PR #205 de (mock)datalaag al bevat en dat hij er later op voortbouwt zodra Issam's backend (#164) er is. Zie logregel #160 hierboven voor het vervolg.
- **Overgenomen door Joran:** _invullen (eigen beoordeling, zie issue #208 "Klaar als")_
- **Afgewezen door Joran:** _invullen_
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
