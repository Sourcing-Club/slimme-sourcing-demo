# Featurekaart: Backend · API en zoeklogica

| | |
|---|---|
| **Issue** | #164 |
| **Eigenaar** | Issam |
| **Leeruitkomsten** | `BSD 2` `DEV 3` |
| **Hangt af van** | backend-skelet, database (#166), AI en bronnen (#167) |
| **Ontwerp** | AOE §5.1, §5.2 |

## Wat moet het doen
De API waar de frontend mee praat, en de logica die een zoekopdracht uitvoert: vacature → zoekplan → bronnen → samenvoegen → beoordelen.

## Acceptatiecriteria
- [ ] Endpoints volgens AOE §5.2 onder `/api/v1`: searches (lijst, starten, status), kandidaten (lijst, detail, besluit), export
- [ ] `POST /searches` geeft **202** en draait de zoekopdracht op de achtergrond
- [ ] JSON in **camelCase** (Pydantic-aliassen), fouten als **problem+json** met `correlationId`
- [ ] Gebruiker ziet alleen eigen zoekopdrachten en kandidaten (autorisatie per endpoint)
- [ ] Dubbele kandidaten uit verschillende bronnen worden samengevoegd (niet alleen op naam)
- [ ] Per harde eis een status + uitleg + bron, zodat de frontend "waarom" kan tonen
- [ ] OpenAPI-spec klopt en is bruikbaar voor de frontend-types
- [ ] pytest: happy flow, 401/403, 404, ongeldige invoer (422 als problem+json), bron die uitvalt

## Let op
- Zoeklogica los van de API-laag (in `services/`), zodat je het apart kunt testen.
- Ideeën uit de demo (iteratie 1) mogen, maar alleen na review en met tests.

## Input voor de AI
- `AGENTS.md`, `01-projectcontext.md`, deze kaart, AOE §5.1–5.3 (tekst), bestaande modellen

## Bewijs
- Endpoints + tests (BSD 2), OpenAPI (input #182), log (DEV 3)
