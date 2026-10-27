# Featurekaart: Scherm 4 · Status en resultaten zoekopdracht

| | |
|---|---|
| **Issue** | #159 |
| **Eigenaar** | Joran |
| **Leeruitkomsten** | `FAD 2` `FAD 3` |
| **Hangt af van** | scherm 3, `GET /api/v1/searches/{id}` (#164), bronnen (#167) |
| **Wireframe** | AOE Bijlage A |

## Wat moet het doen
Laat zien hoe ver de zoekopdracht is, per bron. Als er kandidaten zijn: knop naar scherm 5.

## Acceptatiecriteria
- [ ] **Polling** met TanStack Query (`refetchInterval`) zolang status `202`/bezig is; stopt als klaar of fout
- [ ] Status per bron zichtbaar (bezig, klaar, fout)
- [ ] **Valt een bron uit, dan blijven de andere resultaten zichtbaar met een waarschuwing** (AOE §3.2)
- [ ] Voortgang wordt voorgelezen door een schermlezer (`aria-live="polite"`), niet bij elke poll opnieuw
- [ ] Zoekopdracht klaar ≤ 5 min (meten en noteren voor het testverslag)
- [ ] Tests met MSW: bezig → klaar, één bron fout, hele zoekopdracht fout

## Let op
- Niet sneller pollen dan nodig (bijv. elke 2–3 s) en stoppen als het tabblad verborgen is.

## Input voor de AI
- `AGENTS.md`, `01-projectcontext.md`, deze kaart, `lib/api`, query-keys

## Bewijs
- Scherm + polling-test (FAD 2, FAD 3), eigen AI-log (FAD 6)
