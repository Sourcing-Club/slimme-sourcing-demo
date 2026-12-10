# AGENTS.md – regels voor elke AI-assistent in deze repo

Dit bestand lezen AI-codeerassistenten (Claude Code, GitHub Copilot, Cursor en andere) als eerste.
Mensen: de volledige werkwijze staat in [docs/ai-workflow/README.md](docs/ai-workflow/README.md).

## 1. Lees eerst

1. [docs/ai-workflow/01-projectcontext.md](docs/ai-workflow/01-projectcontext.md) – wat we bouwen, de vaste keuzes en de harde regels.
2. De featurekaart van de taak in [docs/ai-workflow/features/](docs/ai-workflow/features/). De gebruiker noemt welke.
3. De code die je gaat aanpassen. Verzin geen bestanden, functies of endpoints die niet bestaan.

Staat iets niet in deze bestanden? **Vraag het.** Ga niet gokken.

## 2. Werk in deze volgorde

1. **Plan eerst.** Geef een kort plan: welke bestanden, welke stappen, welke tests. Wacht op akkoord.
2. **Klein bouwen.** Eén scherm of één onderdeel per keer. Geen grote ombouw die niet gevraagd is.
3. **Tests erbij.** Bij elke functie hoort een test (Vitest in de frontend, pytest in de backend).
4. **Uitleg erbij.** Sluit af met: wat je deed, welke keuzes je maakte, wat de mens nog moet controleren.

## 3. Harde regels (nooit breken)

- **Geen echte persoonsgegevens.** Niet in code, tests, seeds, prompts of logs. Alleen fictieve testdata.
- **Geen geheimen in de code.** Sleutels en wachtwoorden alleen in `.env` (staat in `.gitignore`).
- **Mens beslist.** De app keurt nooit zelf een kandidaat goed en verstuurt nooit zelf een mail (AI-verordening, hoog risico).
- **AI-label.** Elke tekst die door AI is gemaakt, krijgt in de interface een zichtbaar AI-label.
- **Geen XSS.** Tekst van bronnen en van het taalmodel nooit als HTML tonen (`dangerouslySetInnerHTML` is verboden).
- **Data blijft in de EU.** Het taalmodel draait in onze eigen Open WebUI (eigen server in de EU). Geen externe AI-dienst of tracking toevoegen.
- **Logs zonder persoonsgegevens.** Log met een `correlationId`, niet met namen of profielen.
- **Inloggen:** eigen login (geen Entra ID). Wachtwoorden gehasht, sessie in een HTTPOnly-cookie, max. 8 uur.

## 4. Techniek (vast, zie AOE H4 en H7)

| Deel | Keuze |
|---|---|
| Frontend | Next.js (App Router) + TypeScript, NL Design System, TanStack Query (serverdata), Zustand (ingelogde gebruiker) |
| Backend | Python + FastAPI, PostgreSQL |
| AI | Open-weight model via onze eigen Open WebUI (OpenAI-compatibele API); matching met Kev (lokaal) |
| Draaien | Docker Compose (lokaal) |
| Monitoring | `/health`, Prometheus + Grafana, gestructureerde logging |
| Tests | Vitest + Testing Library + MSW (frontend), pytest (backend), Playwright (e2e), axe + Lighthouse |

Let op: we gebruiken een recente Next.js-versie (16+). APIs kunnen afwijken van wat je kent. Lees eerst de docs in `node_modules/next/dist/docs/` en let op deprecation-meldingen.

Iteratie 2 begint **vanaf nul**. De oude demo staat op branch `prototype/iteration-1`. Gebruik die alleen als referentie als de gebruiker dat vraagt; kopieer er niets blind uit.

## 5. Afspraken voor code

- Namen in de code in het Engels, teksten in de interface in het Nederlands (B1, kort en duidelijk).
- API onder `/api/v1`. JSON in camelCase. Fouten als `application/problem+json` met `correlationId`.
- Lange taken (zoekopdracht): `202 Accepted` en de frontend pollt de status.
- Componenten klein en herbruikbaar. Eerst kijken of NL Design System het al heeft.
- Toegankelijk: WCAG 2.2 AA, alles met toetsenbord te doen, werkt vanaf 320 px breed.

## 6. Na afloop

Vraag de gebruiker om de sessie in het AI-gebruikslog te zetten ([docs/ai-workflow/07-ai-gebruikslog.md](docs/ai-workflow/07-ai-gebruikslog.md)).
Geef daarvoor een korte samenvatting: wat gevraagd, wat gemaakt, wat de mens moet nakijken.
