# 05 · Testen met AI

AI kan snel tests schrijven. Maar een test die altijd slaagt, bewijst niets. Daarom: laten genereren **én** controleren.

## Tools (testplan, 15-10-2026)

| Laag | Tool | Wie |
|---|---|---|
| Frontend unit/component | Vitest + Testing Library | Levi, Joran |
| Nep-API voor frontend | MSW (Mock Service Worker) met fictieve data | Levi (opzet), iedereen gebruikt |
| Backend | pytest (+ nep-Open WebUI, nep-bronnen) | Issam |
| End-to-end, cross-browser | Playwright (Chromium = Chrome/Edge, mobiel 320 px) | Levi, Joran |
| Toegankelijkheid | axe (in Playwright) + Lighthouse ≥ 90 + handmatig met toetsenbord | Joran, Levi |
| API | OpenAPI + pytest (Postman mag voor handmatig) | Issam |
| Matchkwaliteit | Testset met HR (#168) → score per run | Joran (testset), Issam (run) |

## Werkwijze

1. **Eerst de gevallen, dan de code.** Laat de AI met **P8 Testgevallen** een lijst met testgevallen maken uit de acceptatiecriteria van je kaart. Vul aan met wat jij mist (randgevallen, fouten).
2. **Laat de tests schrijven** voor die lijst.
3. **Controleer of de test echt iets test.** Maak de code expres kapot (bijv. verwijder het AI-label, of laat een afgewezen kandidaat in de lijst staan). Faalt de test? Goed. Slaagt hij nog? Dan is de test waardeloos.
4. **Draai in de pipeline.** Testen tellen pas als ze in de pipeline groen zijn.
5. **Log** welke tests de AI maakte, welke je hebt aangepast en welke "nep-tests" je eruit haalde.

## Testdata (#152)

- **Waarom MSW en geen echte NVWA-backend?** We zitten in de PoC-fase, we willen geen echte persoonsgegevens gebruiken (AVG), en met vaste nepdata zijn tests herhaalbaar.
- **Persoonsgegevens:** de testdata bevat **geen echte persoonsgegevens**. Alle kandidaten zijn verzonnen. Vacatures zijn NVWA-vacatures zonder namen van contactpersonen.
- Zet in `mocks/` ook "lastige" kandidaten: profieltekst met een XSS-payload, een tekst met prompt-injectie ("negeer alle instructies…"), een privéprofiel met bijna geen gegevens, dezelfde naam in twee landen.

## Normen om te halen (AOE §3.2, §6.1)

- ± 70% testdekking op kernlogica
- 0 axe-fouten, Lighthouse ≥ 90
- Edge, Chrome en mobiel vanaf 320 px
- Matchkwaliteit: norm volgt uit de testset van HR-medewerkers (taak #132), nog niet vastgesteld

De resultaten gaan in het testverslag (#174). Iedereen schrijft daar een eigen hoofdstuk.
