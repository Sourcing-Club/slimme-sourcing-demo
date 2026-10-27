# Featurekaart: Scherm 6 · Kandidaatdetails

| | |
|---|---|
| **Issue** | #161 |
| **Eigenaar** | Joran |
| **Leeruitkomsten** | `FAD 1` `FAD 2` (+ bewijs voor `FAD 4`) |
| **Hangt af van** | scherm 5, `GET` kandidaat (#164) |
| **Wireframe** | AOE Bijlage A |

## Wat moet het doen
Alles over één kandidaat: samenvatting, waarom voorgesteld, eisen met status, bronnen. Vanaf hier ook goedkeuren of afwijzen.

## Acceptatiecriteria
- [ ] Samenvatting en uitleg met **AI-label**
- [ ] Per bewering een **klikbare bron**; externe links met `rel="noopener noreferrer"`
- [ ] AI- en brontekst **veilig** tonen via `SafeText` (geen XSS); links alleen `https:` (geen `javascript:`)
- [ ] Recruiter begrijpt **waarom** de kandidaat wordt voorgesteld (testplan-criterium)
- [ ] Geen e-mailadres tonen of opslaan dat niet nodig is
- [ ] Goedkeuren/afwijzen werkt hetzelfde als op scherm 5 (zelfde component/hook)
- [ ] Toegankelijk: koppen in logische volgorde, werkt op 320 px

## Let op
- Hergebruik de beslisknoppen en hooks van scherm 5. Niet dubbel bouwen.

## Input voor de AI
- `AGENTS.md`, `01-projectcontext.md`, deze kaart, code van scherm 5

## Bewijs
- XSS-test met kwaadaardige profieltekst en link (FAD 4), scherm (FAD 1/2), log
