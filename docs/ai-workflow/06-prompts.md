# 06 · Vaste prompts

Kopieer, vul de `<…>` in, en geef altijd de genoemde bestanden mee.
Zelfde prompts voor iedereen = beter te vergelijken output, en beter bewijs in de log.
Verbeter je een prompt? Pas hem hier aan via een PR en zet de reden in je log.

---

## P1 · Plan

```
Lees AGENTS.md, docs/ai-workflow/01-projectcontext.md en docs/ai-workflow/features/<kaart>.md.
Schrijf nog GEEN code.
Maak een plan voor deze kaart:
1. Welke bestanden je aanmaakt of wijzigt (bestaande eerst bekijken).
2. De stappen, klein genoeg voor één commit per stap.
3. Welke tests je schrijft, per acceptatiecriterium.
4. Welke vragen of onduidelijkheden je ziet in de kaart of de context.
Wijk niet af van de vaste keuzes. Kun je iets niet weten, zeg dat.
```

## P2 · Twee opties vergelijken

```
Voor <ontwerpkeuze> binnen deze kaart: geef 2 opties.
Per optie: hoe het werkt, voordelen, nadelen, risico voor toegankelijkheid,
beveiliging en onderhoud, en hoe het past bij de vaste keuzes in 01-projectcontext.md.
Geef geen advies welke ik moet kiezen; ik kies zelf.
```

## P3 · Bouwen (één stap)

```
Voer stap <n> uit het plan uit. Alleen deze stap.
Schrijf de test erbij. Houd je aan AGENTS.md (harde regels, conventies).
Sluit af met:
- wat je hebt gedaan,
- welke keuzes je zelf maakte,
- wat ik als mens moet controleren.
```

## P4 · Kritiek op eigen werk

```
Beoordeel de code van deze kaart kritisch met de checklist in
docs/ai-workflow/04-review-en-verbeteren.md en de acceptatiecriteria van de kaart.
Geef per punt: wat er mis is of beter kan, waarom, en hoe ernstig (hoog/midden/laag).
Pas nog niets aan. Wees streng: zoek vooral naar beveiliging, toegankelijkheid,
privacy en dingen die je eerder misschien verzonnen hebt.
```

## P5 · Eisen-analyse (fase A1)

```
Hieronder staan de user stories en kwaliteitseisen uit ons architectuurdocument (AOE H3),
plus docs/ai-workflow/01-projectcontext.md.
1. Zoek tegenstrijdigheden tussen eisen, en tussen eisen en vaste keuzes.
2. Zoek eisen die niet testbaar zijn en stel een meetbare norm voor.
3. Zoek gaten: wat mist er voor <frontend|backend>, gezien de AI-verordening en de AVG?
4. Zet alles in een tabel: eis | probleem | voorstel | bron.
Verzin geen eisen die niet uit de tekst volgen; markeer eigen aannames.
<plak hier AOE H3, zonder persoonsgegevens>
```

## P6 · Opzet-voorstellen (fase A2)

```
Lees AGENTS.md en docs/ai-workflow/01-projectcontext.md.
Maak 3 verschillende opzetten voor de <frontend|backend> van deze PoC, binnen de vaste keuzes.
Laat ze echt verschillen in: mappenstructuur, hoe types tussen backend en frontend
gedeeld worden, hoe lange taken (202 + polling) werken, hoe de AI-aanroep afgeschermd is.
Vergelijk ze in een tabel op: onderhoudbaar, testbaar, veilig, toegankelijkheid,
past bij NL Design System, uitrol in max. 15 minuten.
Noem per opzet het grootste risico.
```

## P7 · Skelet genereren (fase A3)

```
Lees AGENTS.md, docs/ai-workflow/01-projectcontext.md en docs/ai-workflow/03-opzet-genereren.md.
We kozen opzet <naam> (zie hieronder). Bouw het <backend|frontend|pipeline>-skelet
zoals beschreven in tabel A3 en de doelstructuur. Nog geen schermlogica of zoeklogica.
Werk in stappen en laat na elke stap zien hoe ik het kan starten en testen.
<plak de gekozen opzet>
```

## P8 · Testgevallen

```
Maak uit de acceptatiecriteria van docs/ai-workflow/features/<kaart>.md een lijst testgevallen:
normaal, randgeval, fout, toegankelijkheid, beveiliging (XSS, prompt-injectie, autorisatie).
Per testgeval: naam, soort (unit/component/e2e/pytest), invoer, verwachte uitkomst.
Gebruik alleen fictieve data. Schrijf nog geen testcode.
```

## P9 · Samenvatting voor het log

```
Vat deze sessie samen voor ons AI-gebruikslog, in het format van
docs/ai-workflow/07-ai-gebruikslog.md: wat werd gevraagd, wat jij maakte,
welke voorstellen zijn afgewezen of aangepast (zover je dat weet), en wat de mens moet nakijken.
Kort en eerlijk. Overdrijf je eigen bijdrage niet.
```
