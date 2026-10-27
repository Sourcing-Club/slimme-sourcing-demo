# Featurekaart: Scherm 3 · Vacature invoeren

| | |
|---|---|
| **Issue** | #158 |
| **Eigenaar** | Levi |
| **Leeruitkomsten** | `FAD 2` `FAD 3` `DEV 3` |
| **Hangt af van** | skelet, inloggen (#156), `POST /api/v1/searches` (#164) |
| **Wireframe** | AOE Bijlage A |

## Wat moet het doen
Recruiter plakt of uploadt een vacature, controleert de belangrijkste eisen en start de zoekopdracht. Kiest of er in **Nederland** of in de **hele EU** gezocht wordt.

## Acceptatiecriteria
- [ ] Keuze zoekgebied: Nederland of hele EU (uit #158)
- [ ] Verplichte velden gecontroleerd in frontend én backend
- [ ] Start met `useMutation` → backend geeft **202** + id → door naar scherm 4
- [ ] Dubbel klikken start niet twee zoekopdrachten
- [ ] Vacaturetekst wordt nooit als HTML getoond (XSS)
- [ ] Formulier volledig met toetsenbord, foutmeldingen bij het veld (WCAG)
- [ ] Tests: geldige invoer, lege invoer, fout van de API

## Let op
- De vacature gaat naar het taalmodel. Waarschuw de gebruiker geen persoonsgegevens in de tekst te zetten (bijv. naam van een contactpersoon).

## Input voor de AI
- `AGENTS.md`, `01-projectcontext.md`, deze kaart, `lib/api`, gedeelde formuliercomponenten

## Bewijs
- Scherm + tests (FAD 2/3), XSS-check (bijdrage aan FAD 4), log (DEV 3)
