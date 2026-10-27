# Frontend – Slimme Sourcing

Next.js (App Router) + TypeScript met het NL Design System (Rijkshuisstijl Community).

## Starten

```bash
npm install
npm run dev        # http://localhost:3000
npm run typecheck  # TypeScript-controle
npm run lint       # ESLint
npm test           # Vitest (unit- en componenttests)
```

## Mappen (AOE §4.4)

| Map | Wat erin staat |
|---|---|
| `app/` | De schermen van de flow (AOE Bijlage A). Eén map per route |
| `components/` | Gedeelde componenten die op meerdere schermen terugkomen |
| `api/` | Communicatie met de backend (`/api/v1`) |
| `auth/` | Inloggen en routes afschermen |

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
| `ErrorMessage` | Foutmelding, toont ook de `correlationId` uit een problem+json-fout |
| `LoadingStatus` | Laadmelding die een schermlezer voorleest |
| `AiLabel` | Label bij tekst die door AI is gemaakt. Uitleg voor schermlezers zit in het label (geen tooltip) |
| `AiText` | AI-tekst met titel, AI-label en veilige weergave in één. **Gebruik dit voor alle AI-tekst**, dan kan het label niet ontbreken |
| `SafeText` | Toont tekst van bronnen of AI altijd als platte tekst (geen XSS). Lege regel = nieuwe alinea |
| `SourceLink` | Klikbare bron. Alleen veilige `https:`-links worden klikbaar (`lib/safe-url.ts`); anders gewone tekst |

## Tests

Vitest + Testing Library in jsdom (`vitest.config.mts`). Een test staat naast het bestand dat hij test (`*.test.tsx`).
NL Design System-pakketten laden CSS; daarom staan ze in `server.deps.inline` in de config.
