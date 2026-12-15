# 01 · Projectcontext (voor mens én AI)

Dit is het **contextpakket**. Geef dit bestand aan de AI bij elke sessie (of laat de AI het lezen via `AGENTS.md`).
Verandert er een besluit? Pas het eerst hier aan, dan pas in de code. Zo werkt de AI nooit met oude keuzes.

> Bron van waarheid voor besluiten blijft de **AOE (v1.7)**. Dit bestand is een samenvatting ervan.
> Wijkt dit bestand af van de AOE? Dan geldt de AOE en passen we dit bestand aan.

## 1. Wat bouwen we

Een proof of concept (PoC) voor het **NVWA Innovatielab**. HR-medewerkers vinden er zelf kandidaten mee in Europa voor vacatures die moeilijk te vullen zijn (data, management, dierenartsen).

De flow:

1. Recruiter logt in.
2. Recruiter voert een vacature in en kiest: zoeken in Nederland of in de hele EU.
3. Het systeem zoekt in bronnen, analyseert profielen en stelt een benaderingsmail voor.
4. Recruiter beoordeelt elke kandidaat: goedkeuren of afwijzen, mail aanpassen.

Een Word-export is er niet meer (besluit 26-11-2026): die paste niet bij de werkwijze van de HR-medewerker.

**Waarom:** minder afhankelijk zijn van dure Amerikaanse platforms (LinkedIn Recruiter, Indeed), binnen de AVG en de EU AI-verordening.

**PoC-doel (testplan):** onderzoeken of een tool kwalitatief goede kandidaten kan werven.

## 2. Gebruikers

| Rol | Wat doet die | Belangrijk |
|---|---|---|
| Recruiter / HR-medewerker | Zoekopdracht starten, kandidaten beoordelen | Geen technische kennis. Moet zonder uitleg kunnen werken |
| Beheerder (IT-beheer) | Gebruikers en instellingen beheren (scherm 8) | |

**Ontwerpprincipes (AOE §2.2):**
- Werkt zonder uitleg.
- Alles is herleidbaar naar een bron (elke bewering heeft een klikbare bron).
- Het systeem stelt voor, de gebruiker besluit.

## 3. Schermen

| Nr | Scherm | Eigenaar | Issue | Featurekaart |
|---|---|---|---|---|
| 1 | Inloggen | Levi (+ Issam backend) | #156 | [scherm-1-inloggen](features/scherm-1-inloggen.md) |
| 2 | Overzicht zoekopdrachten | Levi | #157 | [scherm-2-overzicht](features/scherm-2-overzicht.md) |
| 3 | Vacature invoeren | Levi | #158 | [scherm-3-vacature](features/scherm-3-vacature.md) |
| 4 | Status en resultaten | Joran | #159 | [scherm-4-status](features/scherm-4-status.md) |
| 5 | Kandidaten beoordelen | Joran | #160 | [scherm-5-beoordelen](features/scherm-5-beoordelen.md) |
| 6 | Kandidaatdetails | Joran | #161 | [scherm-6-kandidaat](features/scherm-6-kandidaat.md) |
| 7 | ~~Word-export~~ vervallen (26-11-2026) | Joran (+ Issam data-endpoint) | #163 | [scherm-7-export](features/scherm-7-export.md) |
| 8 | Beheer | Levi | #162 | [scherm-8-beheer](features/scherm-8-beheer.md) |

Wireframes: AOE Bijlage A.

**Besluit (Joran, 24-11-2026, #175):** het mailvoorstel staat pas in beeld als de recruiter de kandidaat heeft
goedgekeurd (scherm 5 en 6, als uitklapblok). Je mailt alleen wie je goedkeurt, en zo blijft de lijst kort.
Scherm 4 t/m 6 hebben een kruimelpad (Mijn zoekopdrachten › vacature › …). Plan: [joran-ux-kandidaatschermen](../plannen/joran-ux-kandidaatschermen.md).

## 4. Vaste technische keuzes

| Onderwerp | Keuze | Waar vastgelegd |
|---|---|---|
| Frontend-framework | Next.js (App Router), TypeScript | AOE §4.3, H7 (v1.6) |
| Componenten | NL Design System (Rijkshuisstijl Community-tokens, Utrecht-componenten) | AOE §4.1 |
| State | TanStack Query voor serverdata, Zustand voor de ingelogde gebruiker | AOE §4.1 |
| Backend | Python + FastAPI | AOE §4.1 |
| Database | PostgreSQL (+ blob storage waar nodig) | AOE §4.1, §5.3 |
| Inloggen | Eigen login, geen Entra ID. Gehashte wachtwoorden, HTTPOnly-cookie, max. 8 uur | AOE §4.3, §5.1, H7 (v1.6) |
| AI-model | Open-weight model via onze eigen Open WebUI (eigen server in de EU). Exact model kiezen we in de eerste bouwweek | AOE §4.3 (v1.7) |
| Bronnen | ORCID (open API) en LinkedIn – LinkedIn alleen binnen de voorwaarden, na toets privacy officer (#165) | AOE §4.3 (v1.7) |
| Hosting | Lokaal met Docker Compose. Testomgeving in Azure Container Apps (West Europe, NVWA-abonnement), uitrol met GitHub Actions: [docs/azure-uitrol.md](../azure-uitrol.md) | AOE §4.3 (v1.7); Azure: besluit 15-12-2026 (AOE §4.3 nog bijwerken) |
| Monitoring | `/health`, Prometheus + Grafana, gestructureerde logging zonder persoonsgegevens. Grafana toont ook de matchscore (modeldrift) | AOE §4.3 (v1.7) |
| Word-export | **Vervallen.** Paste niet bij de werkwijze van de HR-medewerker. Scherm 7, de link op scherm 5, het `docx`-pakket en het exportblok op beheer zijn uit de frontend. De backend-endpoints voor export en exportlog staan nog (opruimen: zie §10) | Besluit 26-11-2026 (was teambesluit 27-10-2026; AOE H7 nog bijwerken) |
| Tests | Vitest (frontend), pytest (backend), testdata via MSW, e2e met Playwright | Testplan, #152 |

## 5. API-contract (AOE §5.1–5.2)

- Basis: `/api/v1`
- `POST /searches` → start zoekopdracht, antwoord `202 Accepted` + id. Frontend pollt `GET /searches/{id}`.
- `GET /searches` → eigen zoekopdrachten met status.
- `GET /searches/{id}/candidates` of `GET /candidates?searchId=` → kandidaten (exacte vorm: zie AOE §5.2).
- `PATCH /candidates/{id}` → besluit (goedgekeurd/afgewezen) en aangepaste mail.
- `GET /searches/{id}/export` en `/export.csv`: bestaan nog in de backend, maar de frontend gebruikt ze niet meer (Word-export vervallen, 26-11-2026).
- `GET /search-methods` → zoekmethoden met hun status (`state`). Scherm 3 én scherm 8 halen ze hier vandaan.
- `GET /health` → status van app, database en AI-model (de bronnen/zoekmethoden via `GET /search-methods`).
- Alleen beheerder (scherm 8, anders `403`): `GET /admin/model-quality` (goedgekeurd en matchscore per week, modeldrift), `GET /admin/errors` (laatste fouten). `GET /admin/exports` staat nog in de backend; beheer toont het niet meer (26-11-2026).
  - **Besluit (Levi, 04-11-2026):** het beheerscherm toont standaard **4 weken** modeldrift (van de 8), en de **nieuwste 5** fouten (van de 20). Met de knop "Toon meer" (bewust zonder aantal) ziet de beheerder de rest. Op een telefoon (tot 768 px) wordt elke tabelrij een blokje met "kolomnaam – waarde", zodat er niets opzij schuift. De frontend filtert; de backend hoeft hiervoor niets extra te doen.
- **Alle details (voorbeeld-JSON, foutcodes, wat de backend moet bijhouden): [docs/backend-contract.md](../backend-contract.md).** De backend is volgens dit contract gebouwd (Issam, 10-11-2026).
- JSON in **camelCase**. Fouten als **`application/problem+json`** met een `correlationId`.

> Wijkt de exacte route af in AOE §5.2? Dan geldt de AOE. Issam houdt de OpenAPI-spec (`/docs`) bij. De frontend houdt `frontend/api/types.ts` met de hand gelijk aan die spec (besluit Levi, 11-11-2026).

## 6. Data (AOE §5.3)

- Entiteiten: **Gebruiker, ZoekOpdracht, Vacature, Kandidaat, Bron**. Biografie van een kandidaat als JSON.
- Zoekopdracht: max. **30 dagen** bewaren. Kandidaten: max. **4 weken**. **Afgewezen kandidaten direct weg.**
- Filters alleen in `sessionStorage`. Sessie max. 8 uur.
- Naar het taalmodel gaan alleen de vacature en beroepsgegevens. Geen achternaam, geen e-mailadres.
- **E-mailadres van een kandidaat (besluit Issam, 08-12-2026):** we bewaren het openbare e-mailadres uit de bron (nu
  alleen ORCID), zodat de recruiter contact kan opnemen. Het gaat nooit naar het taalmodel en nooit in de logs, en
  valt onder de bewaartermijn van kandidaten. Meenemen in de DPIA en de AVG-grondslag (#165).
- **ORCID (08-12-2026):** tot 1000 profielen per zoekopdracht, met de hele werkervaring per persoon. Alleen profielen
  die bij de regio passen worden bewaard; kiezen wie het beste past is de taak van de matcher.

## 7. Regels uit wet en beleid

- **AI-verordening:** werving is **hoog risico** (bijlage III, punt 4). Dus: mens keurt elke kandidaat goed, AI-label op AI-tekst, logging zonder persoonsgegevens, uitleg waarom een kandidaat wordt voorgesteld.
- **AVG:** dataminimalisatie, bewaartermijnen, art. 14 (mail noemt waar we iemand vonden). Voor echt gebruik is een DPIA nodig (#165).
- **EU:** taalmodel en data blijven binnen de EU (lokaal).

## 8. Kwaliteitseisen en normen (AOE §3.2, §6.1, testplan)

| Eis | Norm |
|---|---|
| Matchkwaliteit | Norm nog niet vastgesteld: volgt uit de testset van HR-medewerkers (AOE §3.2, taak #132). Dierenartsen alleen op vereiste kwalificaties. Recruiter begrijpt waarom |
| Snelheid | Interface reageert ≤ 2 s. Zoekopdracht klaar ≤ 5 min (voorlopig) |
| Bediening | Kandidaat goedkeuren/afwijzen in max. 2 klikken |
| AI-label | Op 100% van de AI-tekst |
| Toegankelijkheid | WCAG 2.2 AA, 0 axe-fouten, Lighthouse ≥ 90, volledig met toetsenbord. Lighthouse meet mobiel (strengste instelling) op de productiebuild met echte backend, in de integratietest (#172) |
| Platform | Edge, Chrome en mobiel vanaf 320 px |
| Betrouwbaarheid | Valt een bron uit, dan blijven de andere resultaten zichtbaar met een waarschuwing |
| Veiligheid | 401 zonder sessie. Geen XSS via gescrapete tekst of AI-tekst. CSP en `nosniff` op elke pagina (`next.config.ts`); scripts met `'unsafe-inline'`, want een nonce kan niet met cacheComponents (besluit Levi, 24-11-2026, #172) |
| Usability | ≥ 90% van de taken lukt bij eerste gebruik |
| Uitrol | ≤ 15 minuten, zonder handwerk. Geen merge zonder review en geslaagde build |
| Tests | ± 70% dekking op kernlogica |

## 9. Wat er al ligt

- **Iteratie 2 begint vanaf nul.** Op deze branch staat geen oude code meer.
- Branch `prototype/iteration-1` = de **demo** (Next.js + Python, SQLite, Entra ID, bronnen OpenAlex/ORCID/GitHub/LinkedIn via zoekmachine). Gebruik dit alleen als **referentie** voor ideeën over zoeklogica, scoring en prompts. Niet overnemen zonder review: de demo wijkt af van de AOE (SQLite, Entra ID, geen TanStack/Zustand, geen tests).
- Bevindingen uit de demo: [docs/referentie/onderzoek-demo-iteratie-1.md](../referentie/onderzoek-demo-iteratie-1.md).

## 10. Open punten (eerst beslissen, dan genereren)

- [ ] **Beheer haalt Lighthouse-performance ≥ 90 nog niet** (mobiel ± 0,81): de blokken laden los en duwen elkaar weg (CLS ± 0,29, gemeten met vier blokken; sinds 26-11-2026 zijn het er drie, opnieuw meten). Oplossen door de blokken samen te tonen als alles geladen is; tot dan staat de performance-check van beheer uit in `tests/integration/lighthouse.spec.ts` (#172).
- [ ] **CI-platform:** gekozen op 15-12-2026: GitHub Actions, ook voor de uitrol naar Azure (niet Azure DevOps). Nog in AOE §4.3 zetten (#155).
- [ ] **Welke AI-codeerassistent mag** binnen de NVWA (en met welke instellingen)? Navragen bij Theo/Rashid. Hoort ook in de reflectie (#180).
- [ ] **Exact taalmodel** in Open WebUI kiezen in de eerste bouwweek (#167).
- [ ] **Word-export vervallen** (26-11-2026). Nog doen: AOE H7 en Bijlage A bijwerken, issue #163 bijwerken, en in de backend `GET /searches/{id}/export`, `/export.csv`, `GET /admin/exports` en de tabel `export_log` opruimen (Issam).
- [ ] **Scoring in de zoekbackend** (voorstel Issam, 06-11-2026): de backend zoekt en verzamelt, maar geeft geen geschiktheidsscore. De AI-velden van een kandidaat (`score`, `explanation`, `summary`, `requirements`, `mailDraft`) blijven leeg. Afstemmen met Joran (scherm 5) en AOE §4.1. Zie [plan zoekbackend](../plannen/issam-zoekbackend.md).
- [ ] **Extra bronnen** naast ORCID en LinkedIn: Exa, Serper en Brave (Amerikaanse diensten; Exa is een AI-zoekmachine) en GitHub. Elke bron is apart aan of uit te zetten; Exa, Serper en Brave staan standaard uit tot de privacy officer akkoord geeft (#165).
- [ ] **AVG-grondslag** voor het verwerken van openbare profielen: afstemmen met de functionaris gegevensbescherming.
