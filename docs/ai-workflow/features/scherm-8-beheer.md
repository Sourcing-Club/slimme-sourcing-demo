# Featurekaart: Scherm 8 · Beheer

| | |
|---|---|
| **Issue** | #162 |
| **Eigenaar** | Levi |
| **Leeruitkomsten** | `FAD 2` `DEV 3` |
| **Hangt af van** | inloggen met rollen (#156), `/health` (#173) |
| **Wireframe** | AOE Bijlage A, rol Beheerder AOE §2.1 |

## Wat moet het doen
Voor IT-beheer: gebruikers beheren en zien of de app en de bronnen werken.

## Acceptatiecriteria
- [ ] Alleen zichtbaar en bereikbaar voor rol **beheerder** (backend geeft 403 voor recruiters)
- [ ] Gebruikers toevoegen, uitzetten, rol wijzigen
- [ ] Status van app, database, AI-model en bronnen uit `/health`
- [ ] Bewaartermijnen tonen (alleen lezen, komen uit #165/#166)
- [ ] Geen kandidaatgegevens op dit scherm
- [ ] Toegankelijk en met toetsenbord te bedienen

## Let op
- De exacte inhoud van dit scherm staat nog niet vast. Check eerst met Bijlage A en Theo wat nodig is. Houd het klein.

## Input voor de AI
- `AGENTS.md`, `01-projectcontext.md`, deze kaart, `lib/store` (rol), `/health`-types

## Bewijs
- Scherm + rol-test (FAD 2), log (DEV 3)
