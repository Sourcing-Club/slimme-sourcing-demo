# API-contract: wat de frontend van de backend verwacht

**Voor:** Issam (backend) · **Van:** Levi (frontend) · **Stand:** 04-11-2026, branch `scherm/beheer` (bevat ook scherm 2 en 3)

De backend is gebouwd volgens dit document; wat anders ging staat onderaan bij
[Antwoord van de backend](#antwoord-van-de-backend-issam-10-11-2026). De exacte vorm staat in de OpenAPI-spec van de
backend (`/docs`); hier staat waarom een endpoint zo is en wat de backend moet bijhouden. Wil iemand iets veranderen?
Pas dan in dezelfde PR dit document, de backend, `frontend/api/types.ts` en de nep-backend in `frontend/mocks/` aan.

> **Niet meer gebruikt (26-11-2026):** de frontend roept endpoint 10 en 15 niet meer aan. De Word-export (scherm 7) en het exportblok op beheer zijn eruit: ze pasten niet bij de werkwijze van de HR-medewerker. De backend heeft de endpoints nog; opruimen is een vervolgtaak (Issam).

## Bericht voor Issam (04-11-2026, beantwoord onderaan)

> Hoi Issam, de frontend van scherm 1, 2, 3 en 8 is klaar tegen een nep-backend. In `docs/backend-contract.md` staan
> alle endpoints die de frontend aanroept, met voorbeeld-JSON en foutcodes. Nieuw voor jou zijn vooral:
>
> 1. `GET /search-methods` krijgt per methode een `state` (`up`/`down`). Scherm 3 en scherm 8 halen de zoekmethoden
>    allebei hier vandaan.
> 2. `GET /health` geeft de status van API, database en AI-model.
> 3. Drie endpoints voor scherm 8 (alleen voor de beheerder, anders 403): `GET /admin/model-quality` (goedgekeurd en
>    matchscore per week), `GET /admin/errors` (laatste fouten) en `GET /admin/exports` (wie exporteerde wat, voor de AVG).
>
> Voor die drie moet de backend iets bijhouden: besluiten tellen bij `PATCH /candidates/{id}` (afgewezen kandidaten
> worden direct verwijderd, dus achteraf tellen kan niet), fouten opslaan met `correlationId` en een export vastleggen
> bij `GET /searches/{id}/export`. Onderaan staan 4 open vragen. Kun je laten weten wat je anders wilt?

## Overzicht

| # | Endpoint | Scherm | Wie mag het | Nieuw of veranderd? |
|---|---|---|---|---|
| 1 | `POST /auth/login` | 1 Inloggen | iedereen | – |
| 2 | `POST /auth/logout` | kop | ingelogd | – |
| 3 | `GET /auth/me` | alle | ingelogd | – |
| 4 | `GET /searches` | 2 Overzicht | ingelogd (eigen zoekopdrachten) | – |
| 5 | `POST /searches` | 3 Vacature | ingelogd | – |
| 6 | `GET /search-methods` | 3 Vacature, 8 Beheer | ingelogd | **veld `state` erbij** |
| 7 | `GET /health` | 8 Beheer | beheerder | **alleen systeem; zoekmethoden via 6** |
| 8 | `GET /admin/model-quality` | 8 Beheer | beheerder | **nieuw** |
| 9 | `GET /admin/errors` | 8 Beheer | beheerder | **nieuw** |
| 10 | `GET /admin/exports` | ~~8 Beheer~~ | beheerder | **niet meer gebruikt** (26-11-2026) |

De schermen 4 tot en met 7 (Joran) hebben hun eigen endpoints; zie [Endpoints van scherm 4 t/m 7](#endpoints-van-scherm-4-tm-7-joran).

## Afspraken voor alle endpoints

| Onderwerp | Afspraak |
|---|---|
| Basis-URL | Alles onder `/api/v1`. De browser praat met dezelfde origin; `frontend/proxy.ts` stuurt het door naar de backend |
| JSON | camelCase. Datums als ISO 8601 in UTC met `Z`, bijv. `"2026-11-04T08:10:00Z"`. Id's als string |
| Sessie | HTTPOnly-cookie, max. 8 uur. De frontend ziet de cookie nooit |
| Geen sessie | `401`. De frontend stuurt dan door naar `/login` |
| Verkeerde rol | `403`. Rollen: `recruiter` en `admin` |
| Fouten | `application/problem+json` met `title` (Nederlands, voor de gebruiker), `status`, `detail` (optioneel) en `correlationId`. Mag ook in de header `X-Correlation-Id` |
| Logging | Met `correlationId`, zonder persoonsgegevens |

Voorbeeld van een fout:

```json
{ "type": "about:blank", "title": "Er ging iets mis op de server", "status": 500, "correlationId": "3f9a-7b21-0c2" }
```

**Waar staat het in de frontend?** Per endpoint één functie in `frontend/api/endpoints.ts`, het type in
`frontend/api/types.ts`, en het nep-antwoord in `frontend/mocks/handlers.ts` en `frontend/mocks/data.ts`. Dat
nep-antwoord is het voorbeeld hieronder.

## Endpoints

### 1. `POST /auth/login`

Body:

```json
{ "email": "recruiter@example.org", "password": "…" }
```

- `200` met de gebruiker (zelfde vorm als bij 3) en de sessiecookie.
- `401` bij een onbekend e-mailadres én bij een verkeerd wachtwoord, met dezelfde melding. Zo verraad je niet of een
  e-mailadres bestaat.

### 2. `POST /auth/logout`

- `204`, sessie ongeldig. `401` als de sessie al verlopen was (de frontend logt dan ook uit).

### 3. `GET /auth/me`

```json
{ "id": "gebruiker-002", "email": "beheerder@example.org", "role": "admin" }
```

- `role` is `"recruiter"` of `"admin"`. Alleen `admin` ziet scherm 8.
- `401` zonder geldige sessie.

### 4. `GET /searches`

Alleen de zoekopdrachten van de ingelogde gebruiker; de backend filtert.

```json
[
  {
    "id": "zoek-001",
    "vacancyTitle": "Inspecteur voedselveiligheid",
    "status": "done",
    "candidateCount": 12,
    "createdAt": "2026-11-02T09:00:00Z",
    "expiresAt": "2026-12-02T09:00:00Z"
  }
]
```

- `status`: `"running"`, `"done"` of `"failed"`. Zolang er één `running` is, vraagt de frontend dit elke 3 s opnieuw.
- `expiresAt`: wanneer de backend de zoekopdracht verwijdert (max. 30 dagen).

### 5. `POST /searches`

`multipart/form-data`, omdat de vacature ook een bestand kan zijn. Precies één van de drie vacaturevelden:

| Veld | Wat |
|---|---|
| `vacancyText` | geplakte tekst |
| `vacancyUrl` | link, alleen `https:` |
| `vacancyFile` | pdf of docx, max. 5 MB |
| `region` | `"nl"` of `"eu"` |
| `methodIds` | id uit endpoint 6; komt één keer per gekozen methode, minstens één |

- `202 Accepted` met `{ "id": "zoek-004" }`. De zoekopdracht loopt daarna op de achtergrond.
- `400`/`422` bij foute invoer. De frontend controleert hetzelfde, maar de backend is leidend.
- `503` als het taalmodel uit staat: zonder taalmodel geen zoekprofiel.
- **Veranderd op 10-12-2026:** `POST /searches` neemt de vacature weer aan (zoals hierboven). Het taalmodel maakt
  het zoekprofiel op de achtergrond en daarna wordt er meteen gezocht, zonder controle door de recruiter. Het veld
  `criteria` is weg. Zie "Automatisch zoeken" onderaan.

### 6. `GET /search-methods` (veranderd: `state` erbij)

```json
[
  { "id": "orcid", "name": "ORCID", "description": "Openbare profielen van onderzoekers", "state": "up" },
  { "id": "github", "name": "GitHub", "description": "Openbare profielen van ontwikkelaars", "state": "down" }
]
```

- Eén plek voor de zoekmethoden: scherm 3 toont ze als keuze, scherm 8 toont hun status. Een nieuwe methode in de
  backend verschijnt dus vanzelf op beide schermen.
- `state`: `"up"` als de bron nu bereikbaar is, anders `"down"`. Een korte cache (bijv. 30 s) is prima, zodat niet elk
  verzoek alle bronnen afgaat.
- `name` ziet de gebruiker, dus in het Nederlands of als merknaam.

### 7. `GET /health` (alleen het systeem)

```json
{
  "checks": [
    { "id": "api", "name": "Backend / API", "state": "up" },
    { "id": "database", "name": "Database", "state": "up" },
    { "id": "ai-model", "name": "AI-model (Open WebUI)", "state": "up" }
  ]
}
```

- **Altijd `200`**, ook als iets stuk is: de storing staat in `state`. Geeft de backend `503`, dan ziet de beheerder
  alleen een foutmelding en niet wélk onderdeel stuk is.
- De frontend roept `/api/v1/health` aan. Zie open vraag 1 als Docker of Prometheus een `/health` zonder inloggen nodig heeft.
- Zoekmethoden horen hier niet bij; die staan in endpoint 6.

### 8. `GET /admin/model-quality` (nieuw)

Goedgekeurd en matchscore per week, voor modeldrift. **Oudste week eerst**, de laatste 8 weken, ook weken zonder
besluiten (dan `reviewedCount: 0`).

```json
[
  { "week": "2026-W44", "reviewedCount": 44, "approvedCount": 32, "averageScore": 76, "modelVersion": "model-2026-10" },
  { "week": "2026-W45", "reviewedCount": 50, "approvedCount": 29, "averageScore": 66, "modelVersion": "model-2026-11" }
]
```

| Veld | Hoe de backend het berekent |
|---|---|
| `week` | ISO-week (`JJJJ-Www`), Nederlandse tijd |
| `reviewedCount` | aantal besluiten in die week: goedgekeurd + afgewezen |
| `approvedCount` | aantal goedgekeurd |
| `averageScore` | gemiddelde `score` (0–100) van de kandidaten die de AI die week voorstelde; `null` als er geen waren. Mag een kommagetal zijn: de frontend rondt af en toont het als percentage (bijv. 77%) |
| `modelVersion` | het taalmodel dat die week de kandidaten voorstelde (het meest gebruikte) |

- **Let op:** afgewezen kandidaten worden direct verwijderd (AVG). Tel daarom bij elk besluit in `PATCH /candidates/{id}`
  (bijv. een tabel of teller per week en model), niet achteraf uit de tabel met kandidaten. Sla daarbij geen
  kandidaatgegevens op, alleen aantallen.
- De frontend rekent het percentage zelf uit. Er is nog geen norm (AOE §3.2: die volgt uit de testset van HR, taak #132),
  dus de frontend waarschuwt niet.
- Stuur altijd alle 8 weken. De frontend toont er standaard 4 en de rest na een klik (projectcontext §5).
- Dezelfde cijfers passen ook als Prometheus-metric voor Grafana (#173).

### 9. `GET /admin/errors` (nieuw)

De laatste 20 fouten, **nieuwste eerst**.

```json
[
  { "id": "fout-003", "occurredAt": "2026-11-04T08:12:00Z", "message": "Zoekmethode niet bereikbaar: GitHub", "correlationId": "3f9a-7b21-2c2" }
]
```

- Uit de gestructureerde logging (niveau `ERROR`). `correlationId` is dezelfde als in de problem+json-fout, zodat de
  beheerder de fout terugvindt.
- `message` is kort en **zonder persoonsgegevens**: geen namen, e-mailadressen, profielen of vacaturetekst.
- De frontend toont `message` altijd als platte tekst, dus HTML erin is geen risico.
- De frontend toont standaard de nieuwste 5 en de rest na een klik. Stuur dus gewoon alle 20.

### 10. `GET /admin/exports` (niet meer gebruikt)

> **Niet meer gebruikt (26-11-2026):** de frontend roept endpoint 10 en 15 niet meer aan. De Word-export (scherm 7) en het exportblok op beheer zijn eruit: ze pasten niet bij de werkwijze van de HR-medewerker. De backend heeft de endpoints nog; opruimen is een vervolgtaak (Issam).

Wie wanneer een kandidatenlijst exporteerde (AVG: verantwoordingsplicht). De laatste 50, **nieuwste eerst**.

```json
[
  {
    "id": "export-002",
    "exportedAt": "2026-11-03T14:30:00Z",
    "userEmail": "recruiter@example.org",
    "searchId": "zoek-001",
    "vacancyTitle": "Inspecteur voedselveiligheid",
    "candidateCount": 4
  }
]
```

- Vastleggen bij elke geslaagde `GET /searches/{id}/export` (scherm 7, Joran #163): wie, welke zoekopdracht, hoe laat,
  hoeveel kandidaten.
- **Geen gegevens van kandidaten** in dit log. `userEmail` is de medewerker, niet de kandidaat.
- De frontend toont standaard de exports van de laatste 4 weken (op `exportedAt`) en de rest na een klik. Stuur dus
  gewoon de laatste 50.
- Het Word-bestand maakt de browser (teambesluit 27-10-2026). De backend ziet dus dat de gegevens zijn opgehaald, niet
  of het bestand is gedownload. Voor de AVG is "opgehaald" genoeg, want dan heeft de medewerker de gegevens.

## Endpoints van scherm 4 t/m 7 (Joran)

**Van:** Joran · **Stand:** 10-11-2026. Gebouwd door de backend (zie het antwoord onderaan). Elk scherm zet hier zijn endpoints bij.

| # | Endpoint | Scherm | Wie mag het |
|---|---|---|---|
| 11 | `GET /searches/{id}/candidates` | 5 Beoordelen | ingelogd (eigen zoekopdracht) |
| 12 | `PATCH /candidates/{id}` | 5 Beoordelen, 6 Kandidaat | ingelogd (eigen zoekopdracht) |
| 13 | `GET /candidates/{id}` | 6 Kandidaat | ingelogd (eigen zoekopdracht) |
| 14 | `GET /searches/{id}` | 4 Status | ingelogd (eigen zoekopdracht) |
| 15 | `GET /searches/{id}/export` | ~~7 Word-export~~ niet meer gebruikt (26-11-2026) | ingelogd (eigen zoekopdracht) |

### 11. `GET /searches/{id}/candidates`

De kandidaten van één zoekopdracht. Afgewezen kandidaten zitten er niet in: die zijn verwijderd.

```json
[
  {
    "id": "kand-sterk",
    "searchId": "zoek-001",
    "name": "Lotte Voorbeeld",
    "email": "",
    "headline": "Levensmiddelentechnoloog, voedselveiligheid",
    "country": "België",
    "location": "Gent, België",
    "details": { "Opleiding": "Bachelor Voedingsmiddelentechnologie (fictief)", "Sinds": "2018-09 - heden" },
    "score": 100,
    "matchGroup": "proposed",
    "decision": "open",
    "explanation": "1 van 1 harde eisen gehaald.",
    "summary": null,
    "profileText": "Levensmiddelentechnoloog sinds 2018 …",
    "requirements": [
      { "id": "eis-1", "label": "Minstens 3 jaar ervaring met inspecties", "mustHave": true, "status": "met", "explanation": "Volgens de beoordeling wel (91% zeker).", "sourceId": null }
    ],
    "sources": [{ "id": "bron-sterk-2", "methodId": "github", "label": "GitHub-profiel", "url": "https://github.example/lotte-voorbeeld" }],
    "mailDraft": "Beste kandidaat, …",
    "mailDraftEditedByUser": false
  }
]
```

- `decision`: `"open"` of `"approved"`. (`"rejected"` komt alleen terug als antwoord op endpoint 12.)
- **Matching (veranderd 02-12-2026).** De backend beoordeelt elke kandidaat op de eisen uit het zoekprofiel
  (`criteria.requirements`). Dat is AI: toon `score`, `explanation`, `matchGroup` en de `requirements` met een AI-label.
  - `matchGroup`: `"proposed"` (alle harde eisen gehaald), `"little_info"` (een harde eis is onbekend of maar deels
    gehaald) of `"fails_requirement"` (een harde eis is niet gehaald). Niemand valt weg: de recruiter kan elke groep
    openen. Advies: alleen `"proposed"` standaard open.
  - `score` (0–100): het percentage gehaalde harde eisen (zonder harde eisen: van alle eisen). **Veranderd
    08-12-2026:** een eis die deels gehaald is (`"partial"`), telt half. Bijv. 1 gehaald en 1 deels van 2 = 75. De
    groepen veranderen niet.
  - `explanation`: korte samenvatting, bijv. "2 van 3 harde eisen gehaald, 1 onbekend."
  - De lijst komt **gesorteerd**: per groep (in de volgorde hierboven), dan op score, dan op gehaalde pluspunten, dan
    in de volgorde waarin de bronnen de kandidaten vonden. Houd die volgorde aan.
  - Staat de matching uit of lukte die niet (zie `matchStatus` bij 14), dan zijn `score`, `matchGroup` en
    `explanation` **`null`** en is `requirements` leeg. De lijst staat dan in de volgorde van de bronnen.
- `summary` en `mailDraft` maakt de backend (nog) niet: **`null`**.
- `requirements[]`: `mustHave` is `true` bij een harde eis en `false` bij een pré. `status`: `"met"`, `"partial"`,
  `"unknown"` of `"not_met"`. `explanation` zegt hoe zeker de beoordeling is. `sourceId` is (nog) `null`: de
  recruiter controleert de beoordeling met de hele `profileText`.
- `sources[].methodId` is het `id` van de zoekmethode uit endpoint 6 (advies Levi). `url` alleen `https:`; al het andere
  toont de frontend als "bron niet te openen".
- `email` (sinds 08-12-2026): het **openbare** e-mailadres uit de bron (nu alleen ORCID), zodat de recruiter contact
  kan opnemen. Lege tekst `""` als de bron er geen gaf. Tonen als platte tekst (eventueel als `mailto:`-link). Het gaat
  nooit naar het taalmodel en nooit in de logs. (Was: "geen e-mailadres"; besluit Issam, 08-12-2026, zie onderaan.)
- `location` en `details` (label en waarde, bijv. "Opleiding") komen van de bron, niet van de AI. De frontend toont ze op
  scherm 5 en 6 als platte tekst, ook als de AI-velden leeg zijn (#175, 24-11-2026).
- `404` als de zoekopdracht niet bestaat of niet van deze gebruiker is.

### 12. `PATCH /candidates/{id}`

Body: een besluit, een aangepaste mail, of allebei. Andere velden: `422`.

```json
{ "decision": "approved" }
```

```json
{ "mailDraft": "Aangepaste tekst van de recruiter" }
```

- `decision`: alleen `"approved"` of `"rejected"`. De app stuurt dit alleen na een klik van de recruiter (mens beslist).
- `mailDraft`: max. 5000 tekens. De backend zet dan `mailDraftEditedByUser` op `true`.
- `200` met de hele kandidaat (zelfde vorm als bij 11).
- Bij `"rejected"` verwijdert de backend de kandidaat direct (AOE §5.3). De frontend haalt hem meteen uit de lijst en zet
  hem terug als de backend een fout geeft.
- `404` als de kandidaat niet (meer) bestaat, `409` als iemand anders hem net heeft beoordeeld.
- Hier telt de backend ook de besluiten voor endpoint 8.

### 13. `GET /candidates/{id}`

Eén kandidaat, in dezelfde vorm als bij 11.

- `404` als de kandidaat niet bestaat, al is afgewezen (dus verwijderd) of niet bij een zoekopdracht van deze gebruiker
  hoort. De frontend toont dan "Deze kandidaat is er niet (meer)".

### 14. `GET /searches/{id}`

Eén zoekopdracht: dezelfde velden als bij 4, plus de voortgang per zoekmethode.

```json
{
  "id": "zoek-002",
  "vacancyTitle": "Dierenarts toezicht",
  "status": "running",
  "candidateCount": 0,
  "createdAt": "2026-11-10T08:00:00Z",
  "expiresAt": "2026-12-10T08:00:00Z",
  "sources": [
    { "methodId": "orcid", "name": "ORCID", "status": "done", "candidateCount": 4 },
    { "methodId": "github", "name": "GitHub", "status": "failed", "candidateCount": 0, "message": "De bron reageerde niet op tijd." }
  ],
  "matchStatus": "running"
}
```

- **`matchStatus` (nieuw, 02-12-2026):** `"off"` (matching staat uit), `"running"` (kandidaten worden beoordeeld),
  `"done"` of `"failed"`. Zolang de kandidaten beoordeeld worden (max. 60 s), blijft `status` `"running"`, ook als alle
  bronnen klaar zijn. Bij `"failed"` is de zoekopdracht toch `"done"`: toon dan de kandidaten zonder beoordeling, met
  een melding zoals "Kandidaten beoordelen lukte nu niet".

- Zolang `status` `"running"` is, vraagt de frontend dit elke 3 s opnieuw. Bij `"done"` of `"failed"` stopt dat. Het
  antwoord mag `200` of `202` zijn: de frontend kijkt naar `status` in de JSON.
- `sources[].methodId` en `name` zijn die van endpoint 6. `status` per bron: `"running"`, `"done"` of `"failed"`.
- Valt één bron uit, dan blijft `status` van de zoekopdracht `"done"` en krijgt alleen die bron `"failed"` met een korte
  `message` (Nederlands, zonder persoonsgegevens). De frontend toont dan een waarschuwing en de andere resultaten.
- `status: "failed"` voor de hele zoekopdracht alleen als er niets is gelukt.
- De knop "Kandidaten beoordelen" komt als `status` `"done"` is en `candidateCount` groter dan 0.
- `404` als de zoekopdracht niet bestaat, is verwijderd (na 30 dagen) of niet van deze gebruiker is.

### 15. `GET /searches/{id}/export` (niet meer gebruikt)

> **Niet meer gebruikt (26-11-2026):** de frontend roept endpoint 10 en 15 niet meer aan. De Word-export (scherm 7) en het exportblok op beheer zijn eruit: ze pasten niet bij de werkwijze van de HR-medewerker. De backend heeft de endpoints nog; opruimen is een vervolgtaak (Issam).

De goedgekeurde kandidaten van één zoekopdracht, als JSON. De browser maakt er het Word-bestand van (teambesluit
27-10-2026); de backend maakt en bewaart geen bestand.

```json
{
  "searchId": "zoek-001",
  "vacancyTitle": "Inspecteur voedselveiligheid",
  "generatedAt": "2026-11-10T09:30:00Z",
  "candidates": [
    {
      "id": "kand-sterk",
      "name": "Lotte Voorbeeld",
      "headline": "Levensmiddelentechnoloog, voedselveiligheid",
      "country": "België",
      "score": 91,
      "decision": "approved",
      "explanation": "Voldoet aan alle harde eisen …",
      "requirements": [],
      "sources": []
    }
  ]
}
```

- **Alleen kandidaten met `decision: "approved"`.** De frontend filtert nog een keer en meldt het aan de recruiter als er
  toch een andere kandidaat in zit, maar de backend is leidend (pytest: een afgewezen of openstaande kandidaat komt nooit
  in dit antwoord).
- De frontend roept dit **alleen aan als de recruiter op "Word-bestand downloaden" klikt**. Het overzicht op scherm 7
  komt uit endpoint 11. Zo is elke aanroep ook echt een export, en klopt het exportlog van endpoint 10.
- `requirements` en `sources` hebben dezelfde vorm als bij 11; de AI-velden mogen ook hier `null` zijn.
- Geen e-mailadres. Niets van dit antwoord in de logs.
- `404` als de zoekopdracht niet bestaat of niet van deze gebruiker is. Een lege lijst (`candidates: []`) is `200`.

## Afstemming met andere branches

| Branch | Wat | Afspraak |
|---|---|---|
| `feat/160-scherm-5-beoordelen` (Joran) | `decision: "approved" \| "rejected"` en `score` 0–100 bij een kandidaat | Endpoint 8 telt precies deze besluiten en deze score |
| `feat/160-scherm-5-beoordelen` (Joran) | Bron bij een kandidaat | Overgenomen (10-11-2026): `sources[].methodId` is het `id` uit endpoint 6 |
| Scherm 7 (Joran, #163) | `GET /searches/{id}/export` | Bij deze aanroep legt de backend endpoint 10 vast. De frontend roept het alleen aan bij de klik op downloaden (endpoint 15) |
| `docs/ai-workflow/01-projectcontext.md` §5 | Korte lijst met endpoints | Verwijst naar dit document voor de details |

## Van nep-backend naar echte backend (klaar, 11-11-2026)

1. De backend levert alle endpoints hierboven (OpenAPI-spec op `/docs`, #164).
2. `frontend/api/types.ts` blijft met de hand bijgehouden en volgt `backend/app/schemas` (besluit Levi, 11-11-2026).
   Genereren met `openapi-typescript` is niet nodig: de vormen kloppen. `modelVersion` is nu `string | null`, zoals
   Issam vroeg.
3. `npm run dev` praat met de echte backend: `frontend/proxy.ts` stuurt `/api/v1` door naar `http://localhost:8000`.
4. De nep-backend in `frontend/mocks/` blijft voor Vitest, de e2e-tests en `npm run dev:mock`, en moet blijven kloppen
   met de backend. Of ze echt op elkaar aansluiten, testen de integratietests (`frontend/tests/integration/`).

## Open vragen

1. **`/health` en inloggen.** Heeft Docker of Prometheus een `/health` zonder sessie nodig? Dan: een open `/health` met
   alleen `ok` voor Docker, en `/api/v1/health` met de details voor de beheerder (403 voor een recruiter).
2. **Bewaartermijn van de logs.** Hoe lang bewaren we het foutenlog en het exportlog? Navragen bij de privacy officer (#165).
3. **Export vastleggen.** Is "gegevens opgehaald" genoeg als export (zie 10)? Zo niet, dan stuurt de frontend na het
   downloaden een `POST /admin/exports`. Dat is meer werk en minder betrouwbaar.
4. **Matchscore op de testset (#168).** Dit scherm laat het oordeel van de recruiters zien (productie). De score op de
   vaste testset hoort in Grafana (#173). Willen we die later ook hier?

## Antwoord van de backend (Issam, 10-11-2026)

**Gebouwd volgens dit document:** endpoint 1–5 en 7, plus voor Joran `GET /searches/{id}` (202 zolang hij loopt),
`GET /searches/{id}/candidates`, `GET /candidates/{id}` en `PATCH /candidates/{id}`. Details in `backend/README.md`.

- `POST /searches`: `vacancyText` of `vacancyFile` (sinds 13-11-2026, zie onderaan). Met `vacancyUrl` geeft de backend
  nog `422` met uitleg.
- `SearchSummary` heeft ook `region`. In `sources` van een zoekopdracht en van een kandidaat staat het id uit
  `GET /search-methods` (bijv. `linkedin-xray`) in het veld `methodId`, zoals hieronder bij "Afstemming" geadviseerd.
- Een kandidaat heeft ook `location` en `details` (label en waarde, bijv. "Opleiding").

- Sessiecookie `sourcing_session`: `HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/`, max. 8 uur (ook bij gebruik).
- `401` bij inloggen heeft de titel "E-mailadres of wachtwoord klopt niet" (zelfde als de nep-backend). Na 5 mislukte
  pogingen per e-mailadres binnen 15 minuten volgt `429` met een `Retry-After`-header en een Nederlandse titel.
- **CSRF:** "alleen JSON-POSTs" kan niet overal, want `POST /searches` stuurt een bestand. Daarom weigert de backend
  elke POST, PUT, PATCH en DELETE van een andere herkomst (`Origin`) met `403`. De herkomst van de frontend moet in
  `ALLOWED_ORIGINS` staan (standaard `http://localhost:3000`). Waar geen bestand is, blijft het JSON.

**Antwoord op de open vragen:**

1. `/health`: ja, allebei. Een open `/health` (alleen `ok`/`down`, `503` bij een storing) voor Docker, en
   `/api/v1/health` zoals endpoint 7: alleen de beheerder, altijd `200`.
2. Bewaartermijn van de logs: wordt instelbaar; de waarde vragen we aan de privacy officer (#165).
3. Export vastleggen bij "gegevens opgehaald": eens, geen `POST /admin/exports`.
4. Score op de testset in Grafana (#173), niet op dit scherm: eens.

**Wat anders gaat (graag reageren):**

- **Vervallen op 02-12-2026:** de backend geeft nu wel een score; zie endpoint 11 en 14. Oude tekst:
  **Geen AI-score in de zoekbackend.** De backend zoekt en verzamelt, maar geeft geen geschiktheidsscore (opdracht,
  AI-verordening hoog risico). Daarom: `score` (Joran) en `averageScore` zijn `null`, `modelVersion` is `null`
  (graag het type in de frontend naar `string | null`), en `/api/v1/health` heeft geen check `ai-model` zolang de
  backend geen AI-model gebruikt. `reviewedCount` en `approvedCount` werken wel.
- `GET /search-methods` geeft naast `id`, `name` en `description` ook `available`, `unavailableReason` en `options`
  (de instellingen per bron als formuliervelden). `state` staat er nu ook in (zie hieronder).

**Erbij gekomen in stap 5 deel 2 (10-11-2026):** endpoint 6, 8, 9 en 10, en de export voor Joran.

- **6. `state`:** `"up"` als de bron is ingesteld, niet dicht is na een blokkade, en (bij onze eigen SearXNG)
  antwoordt op `/healthz`. Exa, Brave en Serper vragen we niets, want elk verzoek kost tegoed. De status is hooguit
  30 seconden oud. Extra veld `stateReason`: waarom `"down"`, bijv. "Kan SearXNG niet bereiken. Draait de
  container?". `available` blijft "is ingesteld": alleen dan accepteert `POST /searches` de methode.
- **8. `/admin/model-quality`:** zoals beschreven: 8 weken, oudste eerst, ook weken met `0`. `averageScore` en
  `modelVersion` zijn `null` (geen AI, zie hierboven).
- **9. `/admin/errors`:** een bron die faalt (bijv. "LinkedIn (via zoekmachine): Kan SearXNG niet bereiken. Draait
  de container?") en elke onverwachte fout ("Onverwachte fout bij GET /api/v1/... (KeyError)."). Niet uit de logging
  zelf, maar uit een eigen tabel met dezelfde `correlationId`: bij een `500` het id uit de problem+json, bij een bron
  het id van `POST /searches`. Extra veld `methodId`: het id van de zoekmethode, of `null`.
- **10. `/admin/exports`:** vastgelegd bij elke geslaagde export. Extra veld `format`: `"json"` of `"csv"`.
- **Export (scherm 7, Joran):** `GET /searches/{id}/export` geeft `ExportData` met alleen de goedgekeurde kandidaten
  en precies de velden van `ExportCandidate`. `409` ("De zoekopdracht loopt nog") zolang hij loopt. Extra:
  `GET /searches/{id}/export.csv` (`;`, UTF-8 met BOM, formules onschadelijk gemaakt), ook in het exportlog.
- **Open vraag 2:** het fouten- en exportlog blijven `RETENTION_LOG_DAYS` dagen staan, standaard 180. Dat is een
  aanname tot de privacy officer een termijn geeft (#165).

**Na de review van Joran op #241 (10-11-2026):**

- **Veldnamen zoals in de frontend:** `SourceProgress` is nu `{methodId, name, status, candidateCount, message?}`
  en `SourceRef` is `{id, methodId, label, url}`: `methodId` zoals `methodIds` bij `POST /searches`, en `name` is de
  naam van de zoekmethode. Zonder melding ontbreekt `message` (in de frontend optioneel).
- `POST /searches` geeft `429` (met `Retry-After`) boven `SEARCHES_PER_HOUR` zoekopdrachten per gebruiker per uur
  (standaard 20), en `413` als het verzoek groter is dan 6 MB.

**Zoeken op een hele vacature, stap 1 (13-11-2026):**

- `POST /searches` leest nu ook `vacancyFile`: pdf of docx, max. 5 MB, herkend aan de inhoud. Een ander soort bestand
  geeft `415`, een te groot bestand `413`, een kapot bestand, een pdf met wachtwoord of een scan zonder tekst `422`;
  steeds met `{ "name": "vacancyFile", "reason": "…" }` in `invalidParams`. `vacancyUrl` geeft nog `422`.
- De backend haalt met regels (nog zonder AI) een zoekprofiel uit de vacature: de functie, de eisen (met soort en of
  het een pré is), het opleidingsniveau en certificaten zoals BOA. Elke bron zoekt daarop.
- ~~`POST /vacancies/analyze`~~ geeft dat profiel als voorstel. **Vervangen in stap 2** door
  `POST /vacancies/analyses` (zie hieronder); het profiel zelf heeft dezelfde vorm.

```json
{
  "vacancyTitle": "Inspecteur natuur (36 uur) - Provincie Voorbeeld",
  "jobTitle": "Inspecteur natuur",
  "alternativeTitles": [],
  "keywords": ["BOA"],
  "requirements": [{ "label": "Je hebt een hbo-opleiding Bos- en natuurbeheer.", "kind": "education", "mustHave": true }],
  "educationLevel": "hbo",
  "aiGenerated": false
}
```

- `kind` is `education`, `experience`, `certification`, `skill` of `other`. `aiGenerated` wordt `true` als straks een
  taalmodel het voorstel maakt (dan een AI-label op scherm 3).
- `GET /searches/{id}` heeft extra het veld `criteria`: het profiel waarop is gezocht (zelfde vorm, zonder
  `aiGenerated`), of `null` bij oudere zoekopdrachten.
- **Voor Levi (stap 3):** als scherm 3 de eisen laat controleren, stuurt de frontend het gecontroleerde profiel mee
  met `POST /searches`. Hoe precies (JSON of formuliervelden) spreken we af als die stap begint.

**Zoeken op een hele vacature, stap 2: het taalmodel (17-11-2026).** Voor Levi, scherm 3:

1. **Analyseren:** `POST /vacancies/analyses` (multipart: `vacancyText` of `vacancyFile`). Antwoord `202`, meteen met
   het voorstel van de vaste regels. Staat het taalmodel aan, dan is `status` nog `"running"`.

```json
{
  "id": "8d3c…",
  "status": "running",
  "profile": {
    "vacancyTitle": "Inspecteur natuur (36 uur) - Provincie Voorbeeld",
    "jobTitle": "Inspecteur natuur",
    "alternativeTitles": [],
    "keywords": ["BOA"],
    "requirements": [{ "label": "Je hebt een hbo-opleiding Bos- en natuurbeheer.", "kind": "education", "mustHave": true }],
    "educationLevel": "hbo"
  },
  "aiGenerated": false,
  "modelVersion": null,
  "message": null
}
```

2. **Pollen:** `GET /vacancies/analyses/{id}` geeft `202` zolang het model bezig is, daarna `200` met `status: "done"`.
   Met een laptop zonder videokaart duurt dat ruim een minuut. Het voorlopige voorstel kan de recruiter al zien.
   - `aiGenerated: true`: het taalmodel werkte mee. **Dan hoort er een AI-label bij** (AGENTS.md §3).
   - `modelVersion`: model en promptversie, bijv. `"ministral-3:3b · vacancy_profile_v1"`.
   - `message`: korte uitleg voor de recruiter, bijv. dat het model nu geen voorstel kon maken (dan blijft het voorstel
     van de regels staan).
   - `404` voor een analyse van een ander, of na een kwartier (alleen in het geheugen; de vacature wordt niet bewaard).
   - `429` als dezelfde recruiter al twee analyses heeft lopen.
3. **Controleren en zoeken:** de recruiter past het profiel aan en de frontend stuurt het mee met `POST /searches` als
   formulierveld `criteria` (JSON, de vorm van `profile`), naast `region` en `methodIds`. De vacature zelf stuur je dan
   niet mee: `criteria` én een vacature geeft `422`. Een fout in het profiel geeft `422` met bijv.
   `{ "name": "criteria.jobTitle", "reason": "te kort" }` in `invalidParams`. Zonder `criteria` werkt het zoals in
   stap 1 (de backend gebruikt de vaste regels).

- LinkedIn X-ray zoekt ook op `alternativeTitles` (OF). Zo vindt hij ook profielen met de Engelse functietitel.
- Met het taalmodel aan heeft `GET /health` (`/api/v1/health`) ook de check `ai-model`. Uit: geen check, zoals nu.

**Zoeken op een hele vacature, stap 3: alleen het taalmodel, met zoektermen (08-12-2026).** Vervangt stap 1 en 2
waar ze verschillen. Vacatures hebben geen vaste opbouw, dus de vaste regels (regex) zijn weg: één service met het
taalmodel maakt van elke vacature de eisen en de zoektermen.

1. **Analyseren:** `POST /vacancies/analyses` (multipart), precies één van:
   - `vacancyText`: geplakte tekst;
   - `vacancyFile`: pdf of docx, max. 5 MB (zoals stap 1);
   - `vacancyUrl`: **alleen** een vacature op werkenvoornederland.nl, bijv.
     `https://www.werkenvoornederland.nl/vacatures/directiesecretaris-NVWA-2026-5774`. De backend haalt de pagina op en
     geeft alles behalve scripts, menu's, footer en cookiemelding aan het taalmodel. Een andere site of een
     overzichtspagina geeft `422`, een vacature die niet (meer) bestaat `422`, een site die niet antwoordt `502`; steeds
     met `{ "name": "vacancyUrl", "reason": "…" }` in `invalidParams`.

   Antwoord `202` met `{ "id": "8d3c…", "status": "running", "profile": null, "modelVersion": null, "message": null }`.
   Staat het taalmodel uit (of niet ingesteld): **`503`**, er is geen terugval meer. `429` bij twee lopende analyses.
2. **Pollen:** `GET /vacancies/analyses/{id}`: `202` zolang het model bezig is, daarna `200` met:
   - `status: "done"` en het voorstel in `profile`, of
   - `status: "failed"`, `profile: null` en de reden in `message` (bijv. "Het taalmodel vond geen eisen in de
     vacature."). De recruiter kan het dan opnieuw proberen.

```json
{
  "id": "8d3c…",
  "status": "done",
  "profile": {
    "vacancyTitle": "Inspecteur natuur (36 uur)",
    "searchTerms": ["Inspecteur natuur", "Toezichthouder natuur", "Nature inspector"],
    "requirements": [{ "label": "Je hebt een hbo-opleiding Bos- en natuurbeheer.", "kind": "education", "mustHave": true }],
    "educationLevel": "hbo"
  },
  "modelVersion": "ministral-3:3b · vacancy_profile_v2",
  "message": null
}
```

   - `searchTerms`: 1 tot 5 zoektermen, **de beste eerst**. `[0]` is de functietitel zoals mensen die op hun profiel
     zetten; daarna synoniemen en de Engelse titel. Elke bron kiest zelf hoeveel hij er gebruikt: LinkedIn X-ray alle
     (OF), Exa de eerste twee plus het opleidingsniveau, ORCID alle (OF).
   - `requirements`: de eisen (max. 20) met `kind` en `mustHave`. Daarop beoordeelt de matching straks elke kandidaat.
   - Weg: `jobTitle`, `alternativeTitles`, `keywords` en `aiGenerated`. Het profiel komt altijd van het taalmodel,
     dus er hoort altijd een AI-label bij. Certificaten staan als eis met `kind: "certification"`.
3. **Controleren en zoeken:** de recruiter bewerkt de eisen (en zo nodig de zoektermen) op scherm 3 en de frontend
   stuurt het profiel mee met `POST /searches` als `criteria`, naast `region` en `methodIds`. **`criteria` is nu
   verplicht**: `vacancyText`, `vacancyUrl` en `vacancyFile` kan `POST /searches` niet meer lezen (zonder `criteria`:
   `422` met `{ "name": "criteria", "reason": "verplicht" }`). Een fout in het profiel geeft bijv.
   `{ "name": "criteria.searchTerms", "reason": "te weinig waarden" }`.

- **Engelse zoektermen bij de EU (15-12-2026).** `POST /vacancies/analyses` heeft een optioneel formulierveld `region`
  (`nl` of `eu`, standaard `nl`). Bij `eu` maakt het taalmodel 5 Nederlandse zoektermen (`searchTerms`) en 5 Engelse
  (`searchTermsEnglish`, 0 tot 5). Bij `nl` is `searchTermsEnglish` leeg. De promptversie is nu `vacancy_profile_v3`.
  - Stuur `searchTermsEnglish` mee in `criteria` bij `POST /searches`. De bronnen gebruiken ze alleen bij `region=eu`.
  - Kiest de recruiter pas na de analyse voor de EU, start de analyse dan opnieuw met `region=eu`.
- `GET /searches/{id}` geeft `criteria` in de nieuwe vorm. Oudere zoekopdrachten (met `jobTitle`) krijgen
  `searchTerms` = `jobTitle` + `alternativeTitles`.
- **Voor Levi:** de frontend stuurt nu nog `vacancyText` naar `POST /searches`; dat geeft `422` tot scherm 3 de
  analyse gebruikt.

## ORCID als bron en e-mailadres bij een kandidaat (Issam, 08-12-2026)

- Nieuwe zoekmethode **`orcid`** in `GET /search-methods`. Staat aan met `ENABLED_SOURCES=…,orcid`. Werkt zonder
  account (anoniem, max. 25.000 verzoeken per dag, ±25 zoekopdrachten van 1000). Met een gratis ORCID public API
  client (`ORCID_CLIENT_ID` en `ORCID_CLIENT_SECRET` in `.env`) wordt dat 100.000 per dag.
- **Ruimer zoeken (15-12-2026):** alle woorden van een zoekterm moeten op het profiel staan, maar niet meer naast
  elkaar. Profielen met de letterlijke term komen eerst.
- Per zoekopdracht bekijkt ORCID tot **1000** profielen (optie `maxResults`). Per profiel vraagt de backend het hele
  record op. Daarna houdt hij alleen de profielen over die bij de regio passen (`nl`: huidige werkgever of adres in
  Nederland; `eu`: EU en EER). Profielen zonder bekend land vallen af.
- **Kandidaat** heeft een nieuw veld `email` (zie endpoint 11). In `details` staan bij ORCID:
  - `Werkervaring`: **alle** dienstverbanden, de lopende eerst, bijv.
    `2019-03 – heden: Senior onderzoeker, Afdeling X, Instituut Voorbeeld (Nederland) | 2016-09 – 2019-02: …`
  - `Opleiding`, `Trefwoorden` en `Publicaties` (aantal en de drie nieuwste titels).
  - De huidige baan staat ook in `headline`, de plaats en het land in `location` en `country`.
- **Voor Joran:** `email` en `details.Werkervaring` op scherm 5/6 tonen (platte tekst). Een ORCID-zoekopdracht kan
  honderden kandidaten geven; `GET /searches/{id}/candidates` heeft (nog) geen paginering.

## Automatisch zoeken: analyse en zoeken in één stap (Issam, 10-12-2026)

Besluit van het team: voorlopig geen controle door de recruiter tussen analyse en zoeken. Die stap komt later.
Dit vervangt "stap 3" uit de vorige sectie.

- `POST /searches` krijgt weer `vacancyText`, `vacancyUrl` of `vacancyFile` (precies één), naast `region` en
  `methodIds`. Het veld `criteria` is weg. Dit is wat de frontend al stuurt: aan de frontend verandert niets.
- In het verzoek: methoden, grens per uur, taalmodel aan (anders `503`) en de vacature lezen (een foute link of
  een fout bestand geeft `422` met het veld in `invalidParams`). Daarna meteen `202` met het id.
- Op de achtergrond: het taalmodel maakt het zoekprofiel, de zoekopdracht krijgt de titel en `criteria` van het
  model, daarna zoeken de bronnen en beoordeelt de matching de kandidaten.
- Tot de analyse klaar is: `vacancyTitle` is `"Vacature wordt geanalyseerd"`, `criteria` is `null` en elke bron
  staat op `running`.
- Mislukt de analyse, dan krijgen de zoekopdracht en elke bron `failed`, met een `message` die begint met "De
  vacature kon niet worden geanalyseerd." Er komt ook een regel in het foutenlog (scherm 8).
- `POST /vacancies/analyses` blijft bestaan voor de latere controlestap.
- **Voor Levi en Joran:** `vacancyTitle` en `criteria` komen nu van het taalmodel. Ze hebben nog geen AI-label op
  scherm 2 en 4.
