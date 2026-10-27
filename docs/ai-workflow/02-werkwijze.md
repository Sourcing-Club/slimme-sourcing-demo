# 02 · Werkwijze: de vaste cyclus per taak

Elke taak in fase B (en elk deel van het skelet in fase A) loopt door dezelfde 6 stappen.
Zo is het werk voorspelbaar, zit er altijd een mens tussen, en heb je na elke taak bewijs.

## De cyclus

### Stap 1 · Pak een featurekaart en issue
- Kies je kaart in [features/](features/) en het bijbehorende issue (#156–#173).
- Zet het issue op **In progress** op het bord.
- Maak een branch vanaf `prototype/iteration-2`: `feat/<issue>-<korte-naam>`, bijvoorbeeld `feat/160-beoordelen`.

### Stap 2 · Laat de AI een plan maken (nog geen code)
- Geef de AI: `AGENTS.md`, `01-projectcontext.md`, je featurekaart en de relevante bestanden.
- Gebruik prompt **P1 Plan** uit [06-prompts.md](06-prompts.md).
- Lees het plan kritisch. Klopt het met de AOE? Mist er iets uit de acceptatiecriteria? Pas het plan aan **voordat** er code komt.
- Twijfel over een ontwerpkeuze? Laat de AI 2 opties geven met voor- en nadelen (P2). Jij kiest en schrijft op waarom.

### Stap 3 · Laat de AI bouwen, in kleine stukken
- Gebruik **P3 Bouwen**. Eén component of endpoint per keer, met test erbij.
- Draai na elk stuk zelf: typecheck, lint, tests. Laat het niet bij "de AI zegt dat het werkt".

### Stap 4 · Review en verbeter (de mens is de baas)
- Loop de checklist in [04-review-en-verbeteren.md](04-review-en-verbeteren.md) af.
- Laat de AI zijn eigen werk kritisch bekijken (**P4 Kritiek**), en beslis zelf wat je overneemt.
- Verbeter tot de acceptatiecriteria van de kaart gehaald zijn.

### Stap 5 · Pull request en review door een teamgenoot
- PR naar `prototype/iteration-2`. Het PR-sjabloon vraagt om het AI-gebruik.
- **Geen merge zonder:** geslaagde build + tests, en akkoord van één teamgenoot.
- **Automatische AI-review:** GitHub Copilot reviewt elke PR met de regels uit [`REVIEW.md`](../../REVIEW.md) en `AGENTS.md`. Dit is een extra check, geen vervanging van de teamgenoot. Lees de opmerkingen, beslis zelf wat je overneemt en noteer in je log wat de AI-review vond (bewijs voor DVO 4 en reflectie #180).
- Reviewer let vooral op: harde regels (AGENTS.md §3), AOE-keuzes, toegankelijkheid.

### Stap 6 · Loggen
- Zet de sessie in je eigen log in [`docs/ai-log/`](../ai-log/) (zie [07-ai-gebruikslog.md](07-ai-gebruikslog.md)).
- Zet de link naar je logregel bij **Logregel** in de PR. Bij de merge zet de bot hem als reactie op het issue.

## Automatisch afvinken en sluiten

De workflow [`taken-bijwerken`](../../.github/workflows/taken-bijwerken.yml) houdt de issues bij. Je hoeft zelf niets af te vinken of te sluiten.

| Jij doet | Wat er gebeurt |
|---|---|
| PR met `Closes #160` wordt gemerged | Jouw regel bij "Wie doet wat" in #160 wordt afgevinkt, met een reactie (+ logregel) |
| PR met `Hoort bij #154` wordt gemerged | Alleen een reactie op #154, niets afgevinkt (voor een deel van je taak) |
| Alle regels in een issue zijn afgevinkt | Issue gaat dicht → op het bord naar **Done** |
| Taak zonder PR (rapport, test, gesprek) | Vink je eigen regel in het issue af; staat alles aan, dan sluit het issue vanzelf |
| Taak af | Je indicator in **📋 Leeruitkomsten &lt;naam&gt;** krijgt een vinkje zodra al je gekoppelde taken af zijn |

Let op: `Closes` werkt hier ook op `prototype/iteration-2` (GitHub doet dat zelf alleen op de standaardbranch), en sluit een gedeeld issue pas als **iedereen** zijn deel af heeft. Elke ochtend en via *Actions → Taken bijwerken → Run workflow* wordt alles nog eens nagelopen.

## Branches

```
main
└── prototype/iteration-2          ← integratiebranch voor deze iteratie
    ├── setup/backend-skelet        (fase A, Issam)
    ├── setup/frontend-skelet       (fase A, Levi)
    ├── setup/pipeline              (fase A, Levi + Issam)
    ├── feat/160-beoordelen         (fase B, Joran)
    └── ...
```

Aan het eind van de iteratie: `prototype/iteration-2` → `develop` → `main`, na de sprintreview met Theo.

## Definition of Done (per kaart)

- [ ] Acceptatiecriteria van de featurekaart gehaald
- [ ] Typecheck, lint en tests groen in de pipeline
- [ ] Tests zelf gecontroleerd (zie [05-testen-met-ai.md](05-testen-met-ai.md))
- [ ] Review-checklist afgelopen, PR goedgekeurd door teamgenoot
- [ ] Geen harde regel gebroken (AGENTS.md §3)
- [ ] AI-gebruikslog bijgewerkt en gelinkt in het issue
- [ ] Is er een besluit genomen? Dan staat het in `01-projectcontext.md` en in AOE H7

## Spelregels voor AI-gebruik

1. **Context altijd mee.** Zonder `01-projectcontext.md` en de featurekaart geen sessie starten. Zo krijg je geen code die tegen de AOE in gaat.
2. **Eerst plan, dan code.** Geen grote stukken code zonder plan.
3. **Jij bent eigenaar van wat je merget.** Snap je een regel niet? Laat het uitleggen of schrijf het om.
4. **Geen echte data in prompts.** Geen persoonsgegevens, geen geheimen, geen interne NVWA-documenten die niet gedeeld mogen worden.
5. **Fouten zijn bewijs.** Deed de AI iets verkeerd? Schrijf het op in je log. Dat heb je nodig voor de reflectie (#180).
6. **Vaste context bijwerken.** Merk je dat de AI steeds hetzelfde fout doet? Voeg een regel toe aan `AGENTS.md` (via een PR). Dat is "het proces verbeteren" (DVO 4).
