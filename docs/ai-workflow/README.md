# AI-workflow – iteratie 2

Hoe wij in iteratie 2 met AI de PoC **Slimme Sourcing** bouwen. Zo werkt iedereen op dezelfde manier, gebruikt de AI steeds dezelfde projectcontext, en levert elke stap bewijs op voor onze leeruitkomsten.

## Het idee in één zin

**Eerst één opzet genereren (het skelet), daarna per scherm en onderdeel specifiek bouwen en verbeteren – elke stap met vaste context, een menselijke review en een regel in het AI-gebruikslog.**

## De twee fases

```mermaid
flowchart TD
    subgraph A["Fase A · Eén opzet (samen, ±1 week)"]
        A1["A1 Eisen analyseren met AI<br/>(AOE H3 → open vragen)"] --> A2["A2 2–3 opzetten laten voorstellen<br/>en vergelijken"]
        A2 --> A3["A3 Keuze vastleggen<br/>(AOE H7)"]
        A3 --> A4["A4 Skelet genereren<br/>backend · frontend · pipeline"]
        A4 --> A5["A5 Skelet reviewen<br/>'walking skeleton' draait"]
    end
    subgraph B["Fase B · Per scherm/onderdeel (iedereen eigen kaarten)"]
        B1["1 Featurekaart + issue pakken"] --> B2["2 AI maakt plan"]
        B2 --> B3["3 AI genereert code + tests"]
        B3 --> B4["4 Zelf reviewen en verbeteren"]
        B4 --> B5["5 Pull request + review teamgenoot"]
        B5 --> B6["6 Loggen in AI-gebruikslog"]
        B6 -.volgende kaart.-> B1
    end
    A5 --> B1
    B --> C["Fase 4 uit PvA: testen, verbeterronde, reflectie"]
```

## Bestanden

| Bestand | Waarvoor |
|---|---|
| [`/AGENTS.md`](../../AGENTS.md) | Korte regels die elke AI-assistent automatisch leest |
| [01-projectcontext.md](01-projectcontext.md) | **De context.** Opdracht, gebruikers, vaste keuzes, API, data, regels. Eén bron van waarheid |
| [02-werkwijze.md](02-werkwijze.md) | De vaste cyclus per taak, branches, Definition of Done |
| [03-opzet-genereren.md](03-opzet-genereren.md) | Fase A: van eisen naar één skelet |
| [features/](features/) | Featurekaart per scherm en onderdeel: eigenaar, issue, leeruitkomst, eisen, aandachtspunten |
| [04-review-en-verbeteren.md](04-review-en-verbeteren.md) | Checklist voor de review en hoe je AI laat verbeteren |
| [05-testen-met-ai.md](05-testen-met-ai.md) | Tests laten maken én controleren |
| [06-prompts.md](06-prompts.md) | Vaste prompts om te kopiëren |
| [07-ai-gebruikslog.md](07-ai-gebruikslog.md) | Hoe je het AI-gebruikslog bijhoudt (#188) |
| [08-leeruitkomsten.md](08-leeruitkomsten.md) | Welke stap welk bewijs oplevert, per persoon |
| [`/docs/ai-log/`](../ai-log/) | De logbestanden zelf (één per persoon) |

## Wie doet wat (kort)

| | Fase A (opzet) | Fase B (eigen kaarten) |
|---|---|---|
| **Issam** | Backend-skelet, database, Docker Compose, backend-pipeline | API en zoeklogica, database en opschonen, AI en bronnen, export-endpoint (data), monitoring |
| **Levi** | Frontend-skelet, NL Design System, gedeelde componenten, frontend-pipeline | Inloggen, scherm 2, 3 en 8 |
| **Joran** | Eisen-check van alle voorstellen, bewaakt deze workflow, basis voor eigen componenten | Scherm 4 (status), scherm 5 (beoordelen), scherm 6 (kandidaat), scherm 7 (Word-export in de frontend, vervallen 26-11-2026) |

Iedereen houdt een eigen AI-gebruikslog bij. Dat is het bewijs voor FAD 6, AIC 6 en DEV 1–6.

## Bronnen

AOE = Architectuur- en ontwerpeisen v1.7 · PvA = Plan van Aanpak · LU = Leeruitkomsten Opleiding ICT 2026 V2.0 · Testplan (concept, 15-10-2026) · issues #152–#192 in deze repo.
