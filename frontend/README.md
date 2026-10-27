# Frontend – Slimme Sourcing

Next.js (App Router) + TypeScript met het NL Design System (Rijkshuisstijl Community).

## Starten

```bash
npm install
npm run dev        # http://localhost:3000
npm run typecheck  # TypeScript-controle
npm run lint       # ESLint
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
| 4 | `/searches/[id]` | #159 |
| 5–7 | beoordelen, kandidaat, export | Joran |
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
| `AiLabel` | Label bij tekst die door AI is gemaakt (opzet, wordt verder uitgewerkt door Joran) |
