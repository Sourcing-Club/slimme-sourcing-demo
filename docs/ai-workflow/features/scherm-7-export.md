# Featurekaart: Scherm 7 · Word-export

| | |
|---|---|
| **Issue** | #163 |
| **Eigenaar** | Joran (frontend), Issam (endpoint) |
| **Leeruitkomsten** | Joran: `FAD 2` `FAD 3` · Issam: `BSD 2` `DEV 3` |
| **Hangt af van** | scherm 5, `GET /api/v1/searches/{id}/export` |
| **Wireframe** | AOE Bijlage A |

## Wat moet het doen
De recruiter ziet welke goedgekeurde kandidaten in de export komen, controleert dat, en downloadt een Word-bestand.

## Besluit (AOE v1.6, H7)
Backend maakt het Word-bestand via `/export` en slaat het **niet** op. Frontend regelt selectie, controle en download.

## Acceptatiecriteria
- [ ] **Geen kandidaat in de export zonder goedkeuring** (backend controleert dit ook, niet alleen de frontend)
- [ ] Overzicht vóór download: wie gaat erin, hoeveel
- [ ] Standaard **geanonimiseerd** (keuze om namen mee te nemen alleen als het mag)
- [ ] AI-tekst in het Word-bestand ook gemarkeerd als AI
- [ ] Bestand wordt niet opgeslagen op de server; geen persoonsgegevens in logs
- [ ] Download werkt in Edge en Chrome; foutmelding als de export mislukt
- [ ] Tests: frontend (alleen goedgekeurde, lege selectie, fout), backend (pytest: afgewezen kandidaat komt er nooit in, tekst met speciale tekens breekt het bestand niet)

## Let op
- Tekst uit bronnen kan rare tekens of code bevatten. Escapen bij het maken van het Word-bestand.

## Input voor de AI
- `AGENTS.md`, `01-projectcontext.md`, deze kaart
- Frontend: scherm 5-hooks · Backend: `api/v1/export.py`, kandidaatmodel

## Bewijs
- Joran: exportscherm + tests (FAD 2/3) · Issam: endpoint + pytest (BSD 2), log (DEV 3)
