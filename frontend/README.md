# Frontend – Slimme Sourcing

Next.js (App Router) + TypeScript met het NL Design System (Rijkshuisstijl Community).

## Starten

```bash
npm install
npm run dev               # http://localhost:3000
npm run typecheck         # TypeScript-controle
npm run lint              # ESLint
npm test                  # Vitest (unit- en componenttests)
npm run test:coverage     # Vitest met testdekking (harde grens: 70% op de kernlogica, zie Tests)
npm run test:e2e          # Playwright: Chrome, Edge en mobiel 320 px (tegen de nep-backend)
npm run test:integration  # Playwright tegen de echte backend (eerst Docker Compose starten, zie Tests)
npm run dev:mock          # Zonder backend of Docker: MSW antwoordt met fictieve data (open via http://localhost:3000)
```

## Mappen (AOE §4.4)

| Map | Wat erin staat |
|---|---|
| `app/` | De schermen van de flow (AOE Bijlage A). Eén map per route |
| `components/` | Gedeelde componenten die op meerdere schermen terugkomen |
| `api/` | Communicatie met de backend (`/api/v1`): client, endpoints, types, query-keys |
| `auth/` | Inloggen en routes afschermen |
| `features/` | Onderdelen van één scherm, per scherm een map (bijv. `features/search-overview/` voor scherm 2, `features/new-search/` voor scherm 3, `features/admin/` voor scherm 8). `features/search-nav/` is de navigatie binnen één zoekopdracht (scherm 4 t/m 7) |
| `mocks/` | Nep-backend (MSW) met **alleen verzonnen** gegevens, voor Vitest, de e2e-tests, tests en (tijdelijk) `dev:mock` |
| `test/` | Hulpjes voor tests (`renderWithQuery`) |

## Schermen

| Nr | Route | Issue |
|---|---|---|
| 1 | `/login` | #156 |
| 2 | `/searches` | #157 |
| 3 | `/searches/new` | #158 |
| 4 | `/searches/[id]` | #159 (Joran) |
| 5 | `/searches/[id]/review` | #160 (Joran) |
| 6 | `/searches/[id]/candidates/[candidateId]` | #161 (Joran) |
| 7 | `/searches/[id]/export` | #163 (Joran) |
| 8 | `/admin` | #162 |

## Componenten

Eerst kijken of het NL Design System het al heeft. Knoppen, formuliervelden en tabellen gebruik je direct uit
`@rijkshuisstijl-community/components-react` (`Button`, `FormFieldTextInput`, `Table`). In `components/` staat alleen wat
we zelf samenstellen:

| Component | Waarvoor |
|---|---|
| `SiteHeader`, `SiteFooter` | Kop en voet op elke pagina (in `app/layout.tsx`) |
| `ErrorMessage` | Foutmelding, toont ook de `correlationId` uit een problem+json-fout. `headingLevel={3}` als de melding in een blok met een eigen h2 staat |
| `PageHeading` | Kop (h1) van een pagina, met een kleine regel context erboven (bijv. de vacature) en iets ernaast (bijv. een status-label) |
| `LoadingStatus` | Laadmelding die een schermlezer voorleest |
| `AiLabel` | Label bij tekst die door AI is gemaakt. Uitleg voor schermlezers zit in het label (geen tooltip) |
| `AiText` | AI-tekst met titel, AI-label en veilige weergave in één. **Gebruik dit voor alle AI-tekst**, dan kan het label niet ontbreken |
| `SafeText` | Toont tekst van bronnen of AI altijd als platte tekst (geen XSS). Lege regel = nieuwe alinea |
| `SourceLink` | Klikbare bron. Alleen veilige `https:`-links worden klikbaar (`lib/safe-url.ts`); anders gewone tekst |
| `StatusLabel` | Status (bezig, klaar, fout) als tekst. Voor een zoekopdracht (scherm 2) en een bron (scherm 4) |

Let op bij `TableHeaderCell`: die zet `scope` niet op de `<th>`. Een rijkop (`scope="row"`) maak je met een gewone
`<th>` en de classes `utrecht-table__header-cell utrecht-table__header--cell-row` (zie `features/search-overview/`).

## Kandidaatschermen: flow en info (scherm 4 t/m 7, #175)

Plan en keuzes: [docs/plannen/joran-ux-kandidaatschermen.md](../docs/plannen/joran-ux-kandidaatschermen.md).
De recruiter loopt per vacature: zoekopdracht (4) → beoordelen (5) → kandidaat (6) → exporteren (7).

| Onderdeel | Bestand | Wat |
|---|---|---|
| Links | `features/search-nav/links.ts` | Alle routes binnen een zoekopdracht op één plek (`searchHref`, `reviewHref`, `candidateHref`, `exportHref`) |
| Kruimelpad | `features/search-nav/SearchBreadcrumb.tsx` | NL Design System `BreadcrumbNav` met `next/link`. Mijn zoekopdrachten › vacature › … ; de laatste stap krijgt `aria-current="page"`. De vacature komt uit `GET /searches/{id}` (zelfde query als scherm 4) |
| Kop met vacature | `features/search-nav/SearchPageHeader.tsx` | Kruimelpad + `PageHeading` met "Vacature: …" erboven (scherm 5 en 7; scherm 4 doet hetzelfde in `SearchStatus`) |
| Stand en volgende stap | `features/review/ReviewProgress.tsx`, `review-stats.ts` | "7 te beoordelen · 2 goedgekeurd", knop "Naar export (2)", melding als alles is beoordeeld. Op scherm 4 en 5. Afgewezen kandidaten zijn verwijderd en tellen niet mee |
| Filter | `features/review/ReviewFilter.tsx` | Keuzerondjes Alle / Te beoordelen / Goedgekeurd met aantallen. Alleen in `sessionStorage` (`review-filter:<id>`) |
| Kaart (scherm 5) | `features/review/CandidateCard.tsx` | Naam + status-label, functie · plaats, oordeel van de AI (score, waarom, eisen als blok met één AI-label), feiten van het profiel, knoppen, link naar scherm 6. Zonder AI-velden één zin uitleg en de profieltekst |
| Feiten van het profiel | `features/review/ProfileFacts.tsx` | `location` en `details` (opleiding, sinds, eerdere functies) en "Gevonden via" met klikbare bronnen (`SourceLink`). Geen AI-tekst |
| Besluit | `features/review/DecisionButtons.tsx`, `useDecision.ts` | Knoppen zonder eigen data: scherm 5 en 6 geven het besluit door. Na goedkeuren "Goedgekeurd" (focus daarheen) en "Toch afwijzen". `useDecisionStates` haalt het laatste besluit per kandidaat uit de mutation-cache, zodat een fout ook zichtbaar blijft als een afgewezen kaart terugkomt. Na afwijzen worden overzicht en status opnieuw opgehaald (het aantal kandidaten daalt) |
| Melding na een besluit | `features/review/CandidateList.tsx` | Verdwijnt een kaart (afgewezen, of goedgekeurd bij filter "Te beoordelen"), dan staat er op die plek een melding met de focus erop |
| Mailvoorstel | `features/review/MailDraft.tsx` (`MailDraftDisclosure`) | Pas na goedkeuren, als uitklapblok (`<details>`). Klapt open direct na goedkeuren |
| Kandidaat (scherm 6) | `features/candidate/CandidateDetail.tsx`, `CandidatePager.tsx` | Inhoud links, "Jouw besluit" rechts (vanaf 1024 px; smaller eronder). Vorige/volgende in de volgorde van scherm 5. Na afwijzen: melding en "Volgende kandidaat" |
| Export (scherm 7) | `features/export/ExportOverview.tsx` | Waarschuwing als er nog kandidaten open staan, "Pas je besluiten aan" onder de lijst, na downloaden terug naar Mijn zoekopdrachten |

**Opmaak van alinea's:** de CSS van NL Design System laadt na `globals.css`. Een eigen class op een `Paragraph` die
`font-weight`, `color` of `margin` zet, verliest daardoor. Zet daarom de tokens: `--nl-paragraph-font-weight`,
`--nl-paragraph-color`, `--nl-paragraph-margin-block-start` en `-end` (zie `globals.css`).

## Data ophalen

| Onderdeel | Bestand | Wat |
|---|---|---|
| TanStack Query | `app/providers.tsx`, `api/query-client.ts` | Eén QueryClient per tab. Opnieuw proberen alleen bij geen verbinding of 5xx; een besluit (mutation) nooit automatisch opnieuw |
| API-client | `api/client.ts` | `apiFetch` naar `/api/v1`, cookie mee. Fout → `ApiError` met titel, detail en `correlationId` (problem+json). `toErrorMessageProps` → `<ErrorMessage>` |
| Endpoints | `api/endpoints.ts` | Eén functie per endpoint, per scherm bij elkaar. **Uitleg en voorbeeld-JSON per endpoint: [docs/backend-contract.md](../docs/backend-contract.md)** |
| Types | `api/types.ts` | Met de hand, volgen `backend/app/schemas`. Verandert de backend een vorm: dit bestand, `mocks/` en het contract samen aanpassen |
| Query-keys | `api/query-keys.ts` | Alle keys op één plek |

Er staat alleen wat een scherm al gebruikt. Een nieuw endpoint zet zijn eigen functie, types, query-key en MSW-handler
erbij, met de route en vorm uit de backend (OpenAPI-spec op `/docs`). Niet vooruit bouwen op aannames (zie PR #197).

De browser praat altijd met dezelfde origin (`/api/v1`). Zo werkt de sessiecookie (HTTPOnly) zonder CORS.
`proxy.ts` stuurt `/api/v1` door naar `BACKEND_URL`. Die wordt bij elk verzoek gelezen, niet bij `next build`: zo werkt één
Docker-image in Docker Compose (`http://backend:8000`) en op een platform. Bij `npm run dev` zonder `BACKEND_URL` is het
`http://localhost:8000`. Ontbreekt `BACKEND_URL` buiten `npm run dev`, dan geeft `/api/v1` een 503 (en een regel in de serverlog).

## Inloggen (#156)

| Onderdeel | Bestand | Wat |
|---|---|---|
| Loginscherm | `app/login/page.tsx`, `auth/LoginForm.tsx` | E-mail + wachtwoord. Fouten staan bij het veld; bij 401 altijd dezelfde melding (verraadt niet óf een e-mailadres bestaat) |
| Ingelogde gebruiker | `auth/user-store.ts` | Zustand, alleen in het geheugen. Geen token of sessie in de browser: die zit in een HTTPOnly-cookie van de backend |
| Afschermen | `auth/AuthGuard.tsx` | In `app/searches/layout.tsx` en `app/admin/layout.tsx`. Zonder sessie door naar `/login`. Nieuwe afgeschermde route? Zet er ook een layout met `AuthGuard` bij. Alleen voor de beheerder: `AdminGuard` erbinnen (#162) |
| Sessie verlopen | `api/query-client.ts` | Elke 401 vergeet de gebruiker; `AuthGuard` stuurt dan door naar `/login` |
| Uitloggen | `auth/UserMenu.tsx` | In de kop. Wist ook alle opgehaalde gegevens uit het geheugen |

`AuthGuard` is gemak voor de gebruiker; de echte beveiliging is de backend (401 zonder geldige sessie).

Testaccounts (verzonnen): `recruiter@example.org` en `beheerder@example.org`. In `dev:mock` en de tests staat het
wachtwoord in `mocks/data.ts`; na herladen ben je in `dev:mock` weer uitgelogd (de nep-backend onthoudt niets). Met de
echte backend maak je ze aan met de seeder, met het wachtwoord uit `SEED_PASSWORD` (zie Integratietests hieronder).

## Overzicht zoekopdrachten (#157)

| Onderdeel | Bestand | Wat |
|---|---|---|
| Scherm | `app/searches/page.tsx`, `features/search-overview/SearchOverview.tsx` | Tabel met de eigen zoekopdrachten: vacature (link naar scherm 4), status, kandidaten, datum en hoe lang nog bewaard. Knop naar scherm 3 |
| Data | `getSearches` in `api/endpoints.ts` | `GET /searches` met `useQuery`. De backend geeft alleen de zoekopdrachten van de ingelogde gebruiker. Zolang er een zoekopdracht bezig is, elke 3 s opnieuw (polling, AOE §5.2). Mislukt dat, dan blijft de lijst staan met een melding en de knop "Opnieuw proberen"; de polling stopt tot dan |
| Datum en bewaren | `features/search-overview/format.ts` | Datum als dd-mm-jjjj (Nederlandse tijd). "Nog X dagen" uit `expiresAt` van de backend (max. 30 dagen) |

## Nieuwe zoekopdracht (#158)

| Onderdeel | Bestand | Wat |
|---|---|---|
| Scherm | `app/searches/new/page.tsx`, `features/new-search/NewSearchForm.tsx` | Vacature als tekst, link of bestand (pdf/docx, max. 5 MB). Zoekgebied Nederland of hele EU. Zoekmethoden uit de backend |
| Controle | `features/new-search/validate-new-search.ts` | Verplichte velden, alleen `https:`-links, bestandstype en -grootte. De backend controleert dit ook |
| Starten | `createSearch` in `api/endpoints.ts` | `POST /searches` als multipart/form-data (er kan een bestand in zitten). Antwoord `202` + id → overzicht (scherm 2) wordt opnieuw geladen, door naar scherm 4 |
| Zoekmethoden | `getSearchMethods` in `api/endpoints.ts` | `GET /search-methods`. De backend bepaalt welke er zijn (bijv. ORCID, GitHub, een AI-zoekmethode), de frontend toont ze als vinkjes |

De backend leest voorlopig alleen de geplakte tekst (`vacancyText`). Met een link of bestand geeft hij `422` met de
uitleg "Plak voorlopig de tekst van de vacature" (docs/backend-contract.md, antwoord van Issam).

## Beheer (#162)

| Onderdeel | Bestand | Wat |
|---|---|---|
| Alleen beheerder | `auth/AdminGuard.tsx`, `app/admin/layout.tsx` | Binnen `AuthGuard`. Een recruiter krijgt een melding in plaats van de pagina. De backend moet een recruiter zelf ook weigeren (403) |
| Link in de kop | `auth/UserMenu.tsx` | "Beheer" staat alleen in de kop als de beheerder is ingelogd. Een link die eruitziet als knop (net als "Uitloggen"), met `aria-current="page"` op `/admin` |
| Pagina | `app/admin/page.tsx`, `features/admin/AdminSection.tsx` | Vier blokken onder elkaar, elk een `<section>` met kop. Niet naast elkaar zoals in de wireframe: dan passen de tabellen niet |
| Status | `features/admin/SystemStatus.tsx` | Systeem (`GET /health`) en zoekmethoden (`GET /search-methods`, **zelfde functie en query-key als scherm 3**) als kaarten met "Werkt"/"Storing". Eén zin bovenaan met wat stuk is. Knop "Opnieuw controleren". Mislukt één van de twee, dan daar een foutmelding en geen samenvatting |
| Modeldrift | `features/admin/ModelQuality.tsx` | `GET /admin/model-quality`. Staafdiagram van het percentage goedgekeurd per week, en een tabel met "Beoordeelde kandidaten" (goedgekeurd + afgewezen), "Gemiddelde matchscore" (als percentage) en model. Geen normlijn en geen waarschuwing: de norm voor matchkwaliteit is nog niet vastgesteld (AOE §3.2, taak #132). De grafiek is `aria-hidden`; de tabel heeft dezelfde cijfers. Standaard de laatste 4 weken, de rest met "Toon meer" |
| Laatste fouten | `features/admin/ErrorLog.tsx` | `GET /admin/errors`: tijd, melding en foutcode (`correlationId`). Melding altijd als platte tekst. Standaard de nieuwste 5, de rest met "Toon meer" |
| Exports (AVG) | `features/admin/ExportLog.tsx` | `GET /admin/exports`: wie wanneer welke kandidatenlijst exporteerde, met het aantal kandidaten. Geen gegevens van kandidaten. Standaard de laatste 4 weken, de rest met "Toon meer" |
| Tabel op een telefoon | `.stack-table` in `app/globals.css`, `test/stack-table.ts` | Tot 768 px wordt elke rij een blokje met "kolomnaam – waarde": niets schuift opzij. Elke cel heeft de kolomnaam als `data-label`, en de rollen (`role="row"`, `role="cell"` …) staan er expliciet op, want Safari vergeet anders dat het een tabel is. `expectStackTable` in de tests controleert beide |
| Meer of minder | `features/admin/ShowMoreButton.tsx` | Eén knop voor de drie blokken hierboven: "Toon meer" / "Toon minder", bewust zonder aantal. Voor een schermlezer staat er onzichtbaar bij waarvan ("Toon meer fouten"). Met `aria-expanded` en `aria-controls` naar de tabel. Alleen te zien als er meer is |
| Rekenen en datums | `features/admin/format.ts` | Percentage (afgerond), "wk 45", datum en tijd in Nederlandse tijd, "binnen de laatste X dagen" |

Alle blokken halen bij elk bezoek opnieuw op (`staleTime: 0`) en hebben een laad-, leeg- en foutstatus.
Zolang de backend geen AI-model gebruikt, zijn `averageScore` en `modelVersion` `null` (het scherm toont "–") en heeft
`/health` geen check voor het AI-model. Zie [docs/backend-contract.md](../docs/backend-contract.md).

## Nep-backend (MSW)

De inlog-endpoints met de twee testaccounts hierboven, 3 zoekopdrachten (klaar, bezig, fout; met zoekgebied) voor het overzicht (#157),
de zoekmethoden (met status) en het starten van een zoekopdracht (#158), en voor beheer (#162) de status, 8 weken modeldrift (de laatste week zakt, na een nieuw model), 7 fouten en 3 exports (één ouder dan 4 weken), zodat je de knoppen "Toon meer" ziet. Voor scherm 4 t/m 7: 9 verzonnen kandidaten (met plaats en gegevens zoals opleiding,
net als de echte backend), waaronder één zonder AI-velden zoals de zoekbackend ze nu stuurt. Nepdata voor een nieuw scherm komt mee met dat scherm.
Altijd verzonnen; links alleen op het gereserveerde domein `.example`. Zet er ook de lastige gevallen uit
[05-testen-met-ai.md](../docs/ai-workflow/05-testen-met-ai.md) in (XSS, prompt-injectie, onveilige links).

| Waar | Hoe | Waarom |
|---|---|---|
| Vitest | `mocks/server.ts`, gestart in `vitest.setup.ts` | Componenten testen zonder netwerk. Een verzoek zonder handler laat de test falen |
| E2e-tests | `mocks/browser.ts` in een productiebuild met `NEXT_PUBLIC_API_MOCKING=enabled` (`playwright.config.ts`) | De kernflow in Chrome, Edge en op 320 px, zonder backend, database of zoekbronnen in de pipeline |
| `npm run dev:mock` | Dezelfde browser-mock in `next dev` | Aan de frontend werken zonder Docker, en de AI-velden (score, uitleg, mailvoorstel) zien die de backend nog niet vult |

De browser-mock start alleen met `NEXT_PUBLIC_API_MOCKING=enabled` (`app/providers.tsx`). `npm run dev` en het
Docker-image praten altijd met de echte backend.

**De nep-backend moet blijven kloppen met de echte.** Verandert een route of vorm in de backend (`backend/app/schemas`),
pas dan in dezelfde PR `api/types.ts`, `mocks/` en [docs/backend-contract.md](../docs/backend-contract.md) aan. Of
frontend en backend echt op elkaar aansluiten, testen de integratietests (`tests/integration/`).

Wat erin staat: de inlog-endpoints met de twee testaccounts hierboven, 3 zoekopdrachten (klaar, bezig, fout) voor het overzicht (#157),
de zoekmethoden (met status) en het starten van een zoekopdracht (#158), en voor beheer (#162) de status, 8 weken modeldrift (de laatste week zakt, na een nieuw model), 7 fouten en 3 exports (één ouder dan 4 weken), zodat je de knoppen "Toon meer" ziet. Nepdata voor een nieuw scherm komt mee met dat scherm.
Altijd verzonnen; links alleen op het gereserveerde domein `.example`. Zet er ook de lastige gevallen uit
[05-testen-met-ai.md](../docs/ai-workflow/05-testen-met-ai.md) in (XSS, prompt-injectie, onveilige links).

## Tests

Vitest + Testing Library in jsdom (`vitest.config.mts`). Een test staat naast het bestand dat hij test (`*.test.tsx`).
NL Design System-pakketten laden CSS; daarom staan ze in `server.deps.inline` in de config.
De nep-backend (MSW) draait in elke test (`vitest.setup.ts`); een verzoek zonder handler laat de test falen.
Componenten met data render je met `renderWithQuery` uit `test/render.tsx`.

**Testdekking:** `npm run test:coverage` meet de kernlogica (`api/`, `auth/`, `components/`, `features/`, `lib/`).
Het testplan noemt ≥ 70% een richtwaarde (optioneel voor de PoC); wij maken er een harde grens van: onder 70% faalt
de pipeline. Het rapport staat daarna in `coverage/index.html`.

**E2e (Playwright, `tests/e2e/`):** de kernflow in de echte Chrome en Edge, en als telefoon op 320 px breed
(`playwright.config.ts`). Playwright maakt zelf een build met de nep-backend in de browser en start die op poort 3100.
Na `page.goto` ben je in de nep-backend weer uitgelogd; log in met `login()` uit `tests/e2e/helpers.ts` en klik verder.
Zonder `--project` draaien alle drie de projecten: dan moeten Chrome én Edge geïnstalleerd zijn. Heb je alleen Chrome,
draai dan `npm run test:e2e -- --project=chrome --project=mobile-320` (de telefoon draait ook in Chrome); met alleen
Edge `npm run test:e2e -- --project=edge`.

**Integratietests (Playwright, `tests/integration/`):** de echte frontend, backend en database samen. Ze testen wat de
nep-backend niet kan: de HttpOnly-sessiecookie, 401 en 403 van de backend, de CSRF-controle (`ALLOWED_ORIGINS`) en of de
antwoorden van de backend passen bij de schermen. Ze wachten niet tot een zoekopdracht klaar is: de backend zoekt dan
echt op internet (traag en elke keer anders).

```bash
docker compose up -d --build --wait                                  # vanuit de root van de repo
docker compose exec backend python -m app.cli seed-test-users        # testaccounts, wachtwoord uit SEED_PASSWORD in .env
npm run test:integration                                             # vanuit frontend/, tegen http://localhost:3000
```

Het wachtwoord komt uit `SEED_PASSWORD` in de `.env` in de root. De frontend moet draaien op een adres uit
`ALLOWED_ORIGINS`, anders weigert de backend het inloggen (403). Draait hij niet op `http://localhost:3000`, zet dan
`INTEGRATION_BASE_URL` op het juiste adres. In de pipeline doet `.github/workflows/integration.yml` dit.
