# Featurekaart: Backend · Database en bewaartermijnen

| | |
|---|---|
| **Issue** | #166 (wacht op #165 voor de definitieve termijnen) |
| **Eigenaar** | Issam |
| **Leeruitkomsten** | `BSD 3` `DEV 3` |
| **Hangt af van** | backend-skelet, datamodel AOE §5.3 |

## Wat moet het doen
PostgreSQL-database volgens het datamodel, die oude gegevens zelf opruimt.

## Acceptatiecriteria
- [ ] Tabellen voor Gebruiker, ZoekOpdracht, Vacature, Kandidaat, Bron (biografie als JSON) met migraties
- [ ] Zoekopdracht na **30 dagen** weg, kandidaten na **4 weken**, **afgewezen kandidaat direct** weg
- [ ] Opschonen draait automatisch (geplande taak) en is te zien in een testrun en in de logs (zonder persoonsgegevens)
- [ ] Termijnen staan in configuratie, niet hard in de code
- [ ] pytest: opschonen met nep-tijd (oude en nieuwe records), cascade (zoekopdracht weg → kandidaten weg)

## Let op
- Termijnen zijn nog niet afgestemd met de privacy officer (#165). Bouw met de waarden uit de AOE en maak ze instelbaar.
- Geen echte persoonsgegevens in seeds.

## Input voor de AI
- `AGENTS.md`, `01-projectcontext.md`, deze kaart, AOE §5.3 (ERD als tekst)

## Bewijs
- Migraties + opschoontest (BSD 3), log (DEV 3)
