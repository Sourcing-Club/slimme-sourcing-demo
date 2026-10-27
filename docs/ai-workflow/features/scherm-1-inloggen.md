# Featurekaart: Scherm 1 · Inloggen

| | |
|---|---|
| **Issue** | #156 |
| **Eigenaar** | Levi (frontend), Issam (backend) |
| **Leeruitkomsten** | Levi: `FAD 2` `FAD 3` `DEV 3` · Issam: `BSD 4` `DEV 3` |
| **Hangt af van** | skelet (fase A) |
| **Wireframe** | AOE Bijlage A |

## Wat moet het doen
Gebruiker logt in met e-mail en wachtwoord. Zonder sessie kom je niet bij de andere schermen. Uitloggen kan altijd.

## Acceptatiecriteria
- [ ] Eigen login, **geen Entra ID** (AOE §4.3, §5.1)
- [ ] Backend: wachtwoorden gehasht (argon2 of bcrypt), sessie als **HTTPOnly**, `Secure`, `SameSite`-cookie, max. **8 uur**
- [ ] Elk endpoint behalve login en `/health` geeft **401** zonder geldige sessie
- [ ] Rollen: recruiter en beheerder (voor scherm 8)
- [ ] Frontend: afgeschermde routes sturen door naar login; ingelogde gebruiker staat in **Zustand** (geen token in `localStorage`)
- [ ] Foutmelding bij verkeerde login zegt niet óf het e-mailadres bestaat
- [ ] Met toetsenbord te bedienen, labels bij velden, fouten gekoppeld aan het veld (WCAG)
- [ ] Bescherming tegen veel pogingen (rate limit of vertraging)

## Let op
- Geen wachtwoorden of sessie-id's in logs.
- CSRF: met `SameSite=Lax/Strict` + alleen JSON-POSTs; leg de keuze vast.
- Testgebruikers alleen in seed-data voor lokaal, met nep-gegevens.

## Input voor de AI
- `AGENTS.md`, `01-projectcontext.md`, deze kaart
- Backend: `core/security`, `api/v1/auth.py`, gebruikersmodel · Frontend: `lib/store`, `app/(login)`, middleware

## Bewijs
- Levi: scherm + Zustand-store + test (FAD 2/3), log (DEV 3)
- Issam: hashing + sessie + 401-tests in pytest (BSD 4), log (DEV 3)
