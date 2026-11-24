# Plan Joran · UX en flow van de kandidaatschermen (scherm 4 t/m 7)

Stap 2 van de werkwijze (prompt P1): eerst het plan, nog geen schermcode.

> **Stand 24-11-2026:** goedgekeurd door Joran (scope scherm 4 t/m 7, mailvoorstel pas na goedkeuren) en gebouwd.
> Afwijkingen van dit plan:
> - Geen aparte melding-store (Zustand): de bevestiging staat op de plek zelf. Scherm 5: een melding op de plek van
>   de kaart. Scherm 6: na afwijzen blijf je op de pagina met een melding en de knop "Volgende kandidaat".
> - Gevonden en opgelost: na een mislukte afwijzing kwam de kaart terug zónder foutmelding (`useDecisionStates`).
> - Gevonden en opgelost: eigen opmaak op alinea's (bijv. vet) werkte niet, omdat de CSS van NL Design System later
>   laadt. Nu via de tokens `--nl-paragraph-*`.
> - Sectiekoppen op scherm 4, 6 en 7 blijven h2, maar zien eruit als h3 (`appearanceLevel={3}`): rustiger.
> - Scherm 4: de kop blijft "Status en resultaten" met "Vacature: …" klein erboven, net als scherm 5 en 7 (niet de
>   vacature als kop). Consequenter, en de integratietests op branch `test/171-e2e-login-vacature-status` zoeken op die tekst.
> - Na afwijzen haalt de app het overzicht en de status opnieuw op: de backend telt het aantal kandidaten omlaag.

| | |
|---|---|
| **Issue** | #175 Tweede ronde verbeteren na testfeedback (Joran: verbeteringen in beoordelingsscherm en export · `FAD 2`) |
| **Schermen** | 4 status (#159), 5 beoordelen (#160), 6 kandidaat (#161), 7 export (#163) |
| **Branch** | vanaf `prototype/iteration-2` |
| **Bron** | eigen doorloop in `dev:mock` op 1280 px en 375 px (24-11-2026), featurekaarten 4–7, `docs/backend-contract.md` (antwoord van de backend, 10-11-2026), code van `backend/app/schemas/candidates.py` |

## 1. Wat er nu misgaat

| # | Scherm | Wat we zagen | Gevolg voor de recruiter |
|---|---|---|---|
| 1 | 4–7 | Geen vaste plek die zegt waar je bent. Scherm 5 en 7 noemen de vacature niet | Welke vacature? Welke stap? |
| 2 | 4–7 | Terug-links staan steeds ergens anders (boven, midden, alleen bij een fout). Scherm 4 en 5 hebben geen weg terug naar het overzicht | Navigatie voelt willekeurig |
| 3 | 5 | De pagina is ± 9.900 px hoog bij 9 kandidaten. Elke kaart heeft de hele mail (8 regels) en de uitleg van elke eis | Geen overzicht, veel scrollen |
| 4 | 5 | Het mailvoorstel staat ook bij kandidaten die nog niet zijn beoordeeld | Je mailt alleen wie je goedkeurt |
| 5 | 5 | De echte backend levert géén AI-velden (score, uitleg, eisen, mail zijn leeg), maar wel `location`, `details` (bijv. opleiding, eerdere functies) en een profieltekst. De kaart toont die niet, wel drie lege meldingen. Zonder eisen staat er geen klikbare bron op de kaart | Met echte data valt er niets te beoordelen; "elke bewering een klikbare bron" wordt niet gehaald |
| 6 | 5, 6 | Na goedkeuren blijft de knop "Goedkeuren" staan; er komt alleen een regel "Status: Goedgekeurd" bij | Is het gelukt? Nog een keer klikken? |
| 7 | 5 | Na afwijzen verdwijnt de kaart zonder melding en valt de focus weg | Toetsenbord en schermlezer raken hun plek kwijt |
| 8 | 5 | De volgende stap (export) is een kleine tekstlink die pas verschijnt na een goedkeuring | Volgende stap is niet te vinden |
| 9 | 6 | Besluit staat onderaan; geen mail; na afwijzen terug naar de lijst; geen "volgende kandidaat" | Heen en weer klikken tussen lijst en details |
| 10 | 6 | Eerst AI-tekst, de gegevens en bronnen van het profiel pas onderaan | Feiten en bron horen bovenaan bij elkaar |
| 11 | 4 | Kop "Status en resultaten". Bij een klare zoekopdracht zie je niet hoe ver je bent met beoordelen | Altijd eerst doorklikken |
| 12 | 7 | Geen vacature, geen waarschuwing als er nog kandidaten openstaan, terug-link midden op de pagina | Te vroeg exporteren |

## 2. De nieuwe flow

```
Mijn zoekopdrachten (2)
└─ Vacature (4)  status, en als hij klaar is: "7 te beoordelen · 2 goedgekeurd"  [Kandidaten beoordelen] [Exporteren]
   ├─ Kandidaten beoordelen (5)  korte kaarten, filter met aantallen, volgende stap bovenaan
   │  └─ Kandidaat (6)  feiten en bron, beoordeling door AI, besluit ernaast, mail na goedkeuren, vorige/volgende
   └─ Exporteren (7)  wie gaat erin, waarschuwing bij open kandidaten, downloaden
```

Op elk scherm hetzelfde kruimelpad (NL Design System `BreadcrumbNav`), bijvoorbeeld:
`Mijn zoekopdrachten › Inspecteur voedselveiligheid › Kandidaten beoordelen › Lotte Voorbeeld`

## 3. Per scherm

### Gedeeld

| Wat | Bestand |
|---|---|
| Kruimelpad met de vacaturetitel (uit `GET /searches/{id}`, zelfde query als scherm 4) | `features/search-nav/SearchBreadcrumb.tsx` |
| Status van een kandidaat als tekst: "Te beoordelen" / "Goedgekeurd" (niet alleen kleur, WCAG 1.4.1) | `features/review/DecisionBadge.tsx` |
| Types erbij die de backend al stuurt: `Candidate.location`, `Candidate.details`, `SearchSummary.region` | `api/types.ts` |
| Fictieve `location` en `details` bij de testkandidaten | `mocks/data.ts` |
| Melding na een besluit die een paginawissel overleeft (alleen in het geheugen, Zustand) | `features/review/review-notice.ts` |

### Scherm 5 · Kandidaten beoordelen

Kaart, van boven naar beneden:
1. Naam (h2) + status-label
2. Functie · plaats en land
3. Kerncijfers als de AI ze maakte: matchscore en "Eisen: 2 van 3 voldaan" (met AI-label). Zonder AI één zin:
   "Nog niet beoordeeld door AI. Kijk zelf naar het profiel en de bron."
4. "Waarom voorgesteld" (AI). Gegevens van de bron (opleiding, sinds, eerdere functies) als lijstje
5. Eisen: status + eis + bron. De uitleg per eis staat op scherm 6. Eén AI-label voor het hele blok
6. "Gevonden via": klikbare bronnen (altijd, ook zonder AI)
7. Knoppen **Goedkeuren** en **Afwijzen** + link "Bekijk hele profiel"
8. Na goedkeuren: label "Goedgekeurd", knop Goedkeuren weg (Afwijzen blijft), uitklapblok "Benaderingsmail" met het voorstel

Boven de lijst:
- Stand: "7 te beoordelen · 2 goedgekeurd" en de knop "Naar export (2)" zodra iemand is goedgekeurd
- Alles beoordeeld: melding "Je hebt alle kandidaten beoordeeld" met de knop naar de export
- Filter als keuzerondjes met aantallen: Alle (9) · Te beoordelen (7) · Goedgekeurd (2). Alleen in `sessionStorage`
- Afwijzen: melding "Pieter Proefpersoon is afgewezen" (`role="status"`) en de focus naar de volgende kandidaat

### Scherm 6 · Kandidaat

- Kruimelpad, naam (h1) + status-label, functie · plaats
- Vanaf 1024 px twee kolommen: links de inhoud, rechts "Jouw besluit" (blijft in beeld bij scrollen). Smaller: onder de inhoud
- Inhoud: Waarom voorgesteld (AI) → Eisen met uitleg en bron (AI) → Over deze kandidaat (gegevens van de bron,
  samenvatting door AI, tekst van het profiel) → Bronnen
- Besluit: knoppen; na goedkeuren het mailvoorstel (zelfde `MailDraft` als scherm 5)
- Vorige / volgende kandidaat, in dezelfde volgorde als scherm 5
- Na afwijzen door naar de volgende kandidaat, met melding. Geen volgende: terug naar de lijst, met melding

### Scherm 4 · Zoekopdracht

- "Vacature: …" klein boven de kop (zoals scherm 5 en 7); daaronder gestart op, zoekgebied en hoe lang nog bewaard
- Klaar: blok "Kandidaten" met de stand en de knoppen "Kandidaten beoordelen" (of "Verder met beoordelen") en "Exporteren"
- Bezig: voortgang en bronnen zoals nu (polling blijft gelijk)

### Scherm 7 · Exporteren

- Kruimelpad met de vacature
- Waarschuwing als er nog kandidaten openstaan: "Nog 7 kandidaten te beoordelen. Die komen niet in het bestand." + link
- Lijst met goedgekeurde kandidaten, met "Lijst aanpassen" direct eronder
- Na het downloaden: link terug naar Mijn zoekopdrachten

## 4. Wat bewust hetzelfde blijft

- Mens beslist: 1 klik, geen knop "alles goedkeuren", de app verstuurt niets
- AI-label op alle AI-tekst (`AiText`, `AiLabel`), externe tekst via `SafeText`, links via `SourceLink`
- Filter alleen in `sessionStorage`; export alleen goedgekeurd en `GET /export` alleen bij de klik op downloaden
- Geen nieuwe endpoints en geen nieuwe packages

## 5. Keuzes om te bevestigen

1. Het mailvoorstel komt pas na goedkeuren (scherm 5 en 6).
2. Op de kaart één AI-label voor het hele blok "Eisen" (de status per eis is ook een oordeel van de AI). Op scherm 6
   houdt elke uitleg zijn eigen label. Zo blijft het 100% en wordt de kaart rustiger.
3. De uitleg per eis staat alleen op scherm 6; de kaart toont status, eis en bron.

## 6. Tests

- Bestaande tests bijwerken waar een tekst of plek verandert.
- Nieuw: kruimelpad; stand en knop naar export; filter met aantallen (en `sessionStorage`); afwijzen geeft een melding
  en zet de focus op de volgende kandidaat; mail pas na goedkeuren; kaart met echte backend-data (plaats, gegevens,
  bron) zonder AI; vorige/volgende op scherm 6; afwijzen op scherm 6 gaat naar de volgende; scherm 4 toont de stand en
  de knoppen; scherm 7 waarschuwt bij open kandidaten.
- Daarna: typecheck, lint, build, axe op scherm 4–7 en 320 px in de browser.

## 7. Volgorde (elke stap een eigen commit)

1. Gedeeld: types, nepdata, kruimelpad, status-label
2. Scherm 5
3. Scherm 6
4. Scherm 4
5. Scherm 7
6. README, dit plan bijwerken, AI-log
