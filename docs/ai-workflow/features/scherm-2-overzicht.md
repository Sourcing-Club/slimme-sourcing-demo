# Featurekaart: Scherm 2 · Overzicht zoekopdrachten

| | |
|---|---|
| **Issue** | #157 |
| **Eigenaar** | Levi |
| **Leeruitkomsten** | `FAD 2` `FAD 3` `DEV 3` |
| **Hangt af van** | skelet, inloggen (#156), `GET /api/v1/searches` (#164) |
| **Wireframe** | AOE Bijlage A |

## Wat moet het doen
Lijst met de eigen zoekopdrachten van de recruiter, met status (bezig, klaar, fout), datum en aantal kandidaten. Klik → scherm 4. Knop "Nieuwe zoekopdracht" → scherm 3.

## Acceptatiecriteria
- [ ] Data via **TanStack Query** (`useQuery`), met laad-, leeg- en foutstatus
- [ ] Alleen eigen zoekopdrachten (backend filtert op gebruiker)
- [ ] Toont hoe lang een zoekopdracht nog bewaard wordt (max. 30 dagen)
- [ ] Filters alleen in `sessionStorage`
- [ ] Tabel is toegankelijk (kopteksten, bruikbaar op 320 px)
- [ ] Interface reageert ≤ 2 s
- [ ] Test met MSW-data: lege lijst, lijst met 3 items, fout van de API

## Let op
- Gebruik de gedeelde tabel- en statuscomponenten uit het skelet.

## Input voor de AI
- `AGENTS.md`, `01-projectcontext.md`, deze kaart, `lib/api`, `mocks/`

## Bewijs
- Scherm + test (FAD 2/3), log (DEV 3)
