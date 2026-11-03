# AI-gebruikslog – Joran

Bewijs voor: FAD 6, AIC 6. Format: [07-ai-gebruikslog.md](../ai-workflow/07-ai-gebruikslog.md). Nieuwste bovenaan.

### 2026-11-03 · #208 AI laten verantwoorden: waarom is PR #197 niet gemerged · review
- **Fase:** review
- **Indicator:** AIC 2, FAD 6
- **Tool + model:** Claude (agent met toegang tot de repo en de issues) · Sonnet 5 en Opus 5.5
- **Context meegegeven:** PR #197 (diff + review van Levi), PR #205, `docs/ai-log/levi.md`, `docs/plannen/joran-scherm-4-7.md`, `AGENTS.md`, issues #206 en #208
- **Prompt:** "De frontend die ik deed was afgewezen omdat er te veel aannames gemaakt zijn, zorg dat je het nu op de goede manier doet, kijk naar de GitHub-issues."
- **Output (verantwoording door de AI):**
  - **Aannames in #197:** de hele datalaag voor scherm 4–7 in één PR (29 bestanden, 2330 regels). Routes en types zijn gegokt tot de OpenAPI-spec er is (#164). Er zit een doorgeefluik in (`app/api/v1/[...path]/route.ts`) dat niet in het plan stond. Gedeelde bestanden zijn aangepast (`package.json`, `eslint.config.mjs`, `vitest.setup.ts`).
  - **Waarom deze opzet:** client, TanStack Query, types en MSW horen technisch bij elkaar, dus de AI zette alles in één keer neer. Dat botst met AGENTS.md §2 ("klein bouwen, één onderdeel per keer").
  - **Waarom afgewezen (review Levi: "nog niet nodig en te veel aannames"):** waarschijnlijk omdat er nog geen scherm was dat de datalaag gebruikte. Een dag later heeft Levi `feat/154-datalaag` in zijn inlog-branch gemerged en er het inloggen op gebouwd (PR #205, commit `62a1dbf`, zie ook `docs/ai-log/levi.md`). De datalaag komt dus via #205 alsnog binnen. Wat Levi precies bedoelde met "te veel aannames" weet de AI niet zeker: navragen.
- **Fouten van de AI (deze sessie):**
  - Concludeerde eerst dat Levi dezelfde datalaag zelf opnieuw had gebouwd ("dubbel werk"). Dat was alleen op bestandsnamen gebaseerd, niet op de commits. Na controle van de commits rechtgezet, ook in de reacties op #206 en #208.
  - Bouwde zonder plan en zonder akkoord scherm 5 (PR #223), bovenop Levi's branch. Dat is dezelfde fout als bij #197. De PR is gesloten zonder merge.
- **Overgenomen:** _invullen door Joran_
- **Aangepast:** _invullen_
- **Afgewezen:** _invullen_
- **Gecontroleerd met:** commitgeschiedenis van #205 vergeleken met #197 (`62a1dbf` = de #197-commit), log van Levi gelezen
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
