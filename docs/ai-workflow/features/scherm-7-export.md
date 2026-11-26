# Featurekaart: Scherm 7 · Word-export

> **Vervallen (26-11-2026).** De Word-export paste niet bij de werkwijze van de HR-medewerker en is uit de frontend gehaald: de pagina `/searches/[id]/export`, de link op scherm 5, `features/export/`, het `docx`-pakket en het exportblok op beheer (scherm 8). De backend-endpoints `GET /searches/{id}/export`, `/export.csv` en `GET /admin/exports` staan nog; opruimen is een vervolgtaak (Issam). Deze kaart blijft staan als verslag van wat er gebouwd was; de code staat in de git-geschiedenis (#163).

| | |
|---|---|
| **Issue** | #163 |
| **Eigenaar** | Joran (Word-bestand + scherm), Issam (data-endpoint) |
| **Leeruitkomsten** | Joran: `FAD 2` `FAD 3` · Issam: `BSD 2` `DEV 3` |
| **Hangt af van** | scherm 5, `GET /api/v1/searches/{id}/export` |
| **Wireframe** | AOE Bijlage A |

## Wat moet het doen
De recruiter ziet welke goedgekeurde kandidaten in de export komen, controleert dat, en downloadt een Word-bestand.

## Besluit (team, 27-10-2026)
**De frontend maakt het Word-bestand**, in de browser. De backend levert via `GET /api/v1/searches/{id}/export` alleen de **goedgekeurde** kandidaten als JSON. Er wordt niets opgeslagen.

> Dit wijkt af van AOE v1.6 H7 (daar maakte de backend het bestand). AOE H7 moet een nieuwe rij krijgen met dit besluit en de reden.

## Acceptatiecriteria
- [ ] **Geen kandidaat in de export zonder goedkeuring** (backend controleert dit ook, niet alleen de frontend)
- [ ] Overzicht vóór download: wie gaat erin, hoeveel
- [ ] Standaard **geanonimiseerd** (keuze om namen mee te nemen alleen als het mag)
- [ ] AI-tekst in het Word-bestand ook gemarkeerd als AI
- [ ] Bestand wordt niet opgeslagen op de server; geen persoonsgegevens in logs
- [ ] Download werkt in Edge en Chrome; foutmelding als de export mislukt
- [ ] Tests: frontend (alleen goedgekeurde, lege selectie, fout), tekst met speciale tekens of code breekt het bestand niet · backend (pytest: afgewezen kandidaat komt nooit in de JSON)

## Let op
- Tekst uit bronnen kan rare tekens of code bevatten. Altijd als platte tekst in het bestand zetten, nooit als HTML of opmaakcode.
- Kies de Word-bibliotheek in het plan (P1/P2): bestaat hij echt, wordt hij onderhouden, werkt hij in de browser zonder externe dienst?

## Input voor de AI
- `AGENTS.md`, `01-projectcontext.md`, deze kaart
- Frontend: scherm 5-hooks, `lib/api` · Backend: `api/v1/export.py`, kandidaatmodel

## Bewijs
- Joran: exportscherm + Word-bestand + tests (FAD 2/3) · Issam: data-endpoint + pytest (BSD 2), log (DEV 3)
