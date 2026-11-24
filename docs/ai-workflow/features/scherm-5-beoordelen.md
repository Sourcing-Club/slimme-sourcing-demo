# Featurekaart: Scherm 5 · Kandidaten beoordelen

| | |
|---|---|
| **Issue** | #160 |
| **Eigenaar** | Joran |
| **Leeruitkomsten** | `FAD 1` `FAD 2` `FAD 3` (+ bewijs voor `FAD 4`, `FAD 5`, `FAD 6`) |
| **Hangt af van** | skelet, scherm 4, `GET` kandidaten en `PATCH /candidates/{id}` (#164) |
| **Wireframe** | AOE Bijlage A, ontwerp uit #15 |

## Wat moet het doen
De recruiter ziet de voorgestelde kandidaten met score en korte uitleg, en keurt goed of af. Per kandidaat staat een voorstel voor een benaderingsmail dat de recruiter kan aanpassen.

## Acceptatiecriteria
- [ ] Data via **TanStack Query**; besluit opslaan met `useMutation` + optimistic update en terugdraaien bij een fout
- [ ] Goedkeuren of afwijzen in **max. 2 klikken**
- [ ] **AI-label** op 100% van de AI-tekst (uitleg, mailvoorstel)
- [ ] Per harde eis een status (Voldaan / Deels / Onbekend / Niet voldaan) met uitleg
- [ ] **Elke bewering heeft een klikbare bron** (link naar het profiel/de bron)
- [ ] Afgewezen kandidaat verdwijnt direct (backend verwijdert hem, AOE §5.3)
- [ ] Mailvoorstel aanpasbaar; de mail noemt waar we de kandidaat vonden (art. 14 AVG); **niets wordt automatisch verstuurd**
- [ ] Profiel- en AI-tekst via `SafeText`, nooit als HTML (XSS)
- [ ] Volledig met toetsenbord, 0 axe-fouten, werkt op 320 px
- [ ] Tests: goedkeuren, afwijzen, fout bij opslaan, AI-label aanwezig, XSS-payload in profieltekst wordt als tekst getoond

## Let op
- Dit is het hart van "mens beslist" (AI-verordening). Geen knop "alles goedkeuren".
- Filters (bijv. alleen open kandidaten) alleen in `sessionStorage`.
- **Besluit 24-11-2026 (#175):** het mailvoorstel staat er pas na goedkeuren (uitklapblok). Zie `01-projectcontext.md` §3.

## Input voor de AI
- `AGENTS.md`, `01-projectcontext.md`, deze kaart
- `components/AiLabel`, `components/SafeText`, `lib/api`, `mocks/` (fictieve kandidaten, inclusief één met een XSS-payload)

## Bewijs
- FAD 1: ontwerp → scherm, met verwijzing naar interviews/validatie
- FAD 2/3: componenten + koppeling + state
- FAD 4/5: XSS- en axe-test, unit- en e2e-test (komt in #171, #172)
- FAD 6: log met wat je overnam en aanpaste
