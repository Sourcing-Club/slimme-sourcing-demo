# 04 · Review en verbeteren

AI maakt snel code die er goed uitziet maar niet altijd klopt. Daarom heeft elke stap een menselijke review. Gebruik deze checklist bij stap 4 (zelf) en stap 5 (teamgenoot).

## Checklist

### Klopt het met het project?
- [ ] Doet het wat de featurekaart vraagt, en niet meer?
- [ ] Volgt het de vaste keuzes (Next.js, NL Design System, TanStack Query, Zustand, FastAPI, PostgreSQL, eigen login)?
- [ ] Geen verzonnen endpoints, velden of packages? (Check of een package echt bestaat en onderhouden wordt.)

### Harde regels
- [ ] Geen echte persoonsgegevens, geen geheimen
- [ ] Mens beslist: niets wordt automatisch goedgekeurd of verstuurd
- [ ] AI-label op alle AI-tekst
- [ ] Geen `dangerouslySetInnerHTML`, geen HTML uit bronnen of AI; links alleen `https:`
- [ ] Logs zonder persoonsgegevens, met `correlationId`

### Kwaliteit
- [ ] Tests aanwezig en zelf gecontroleerd (zie [05-testen-met-ai.md](05-testen-met-ai.md))
- [ ] Toegankelijk: toetsenbord, labels, focus zichtbaar, 320 px, axe zonder fouten
- [ ] Laad-, leeg- en foutstatus netjes afgehandeld
- [ ] Code begrijpelijk: snap ik elke regel? Kan een ander dit overnemen?
- [ ] Geen dubbele code: is er al een component of hook voor?

### Beveiliging (OWASP)
- [ ] Invoer gecontroleerd in de backend (niet alleen frontend)
- [ ] Autorisatie per endpoint (eigen data, rol)
- [ ] Profieltekst wordt aan het model gegeven als data, niet als instructie (prompt-injectie)

## Verbeteren met AI

1. Laat de AI zijn eigen code beoordelen met **P4 Kritiek** ([06-prompts.md](06-prompts.md)) en deze checklist.
2. Vergelijk zijn punten met je eigen review. **Jij** kiest wat je aanpast.
3. Verbeter in kleine stappen en draai na elke stap de tests.
4. Noteer in je log: wat vond de AI, wat vond jij, wat heb je afgewezen en waarom.

## Wanneer stop je met de AI?

- Na 3 pogingen nog steeds fout? Stop. Lees de code zelf, zoek in de docs, vraag een teamgenoot of Rashid.
- De AI gaat iets ombouwen wat niet gevraagd is? Terugdraaien en de vraag kleiner maken.
- Schrijf zulke momenten op. Ze zijn waardevol voor de reflectie (#180).

## Verbeterronde na de tests (fase 4, #175)

Na de testweek komt er een lijst met verbeterpunten (#174). Die pak je op met dezelfde cyclus:
één verbeterpunt = één kleine taak = één PR = één logregel. Zo zie je in de log precies wat er verbeterd is en hoe.
