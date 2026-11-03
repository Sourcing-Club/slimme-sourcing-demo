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
- Backend: `core/security`, `api/v1/auth.py`, gebruikersmodel · Frontend: `auth/user-store.ts` (Zustand), `app/login`, `auth/AuthGuard.tsx`

## Gebouwd (frontend, afwijking van het eerste plan)
- Store in `auth/user-store.ts` in plaats van `lib/store`: de map `auth/` is volgens AOE §4.4 de plek voor inloggen en afschermen.
- Afschermen met `AuthGuard` (client) in `app/searches/layout.tsx` en `app/admin/layout.tsx`, niet met middleware/`proxy.ts`. De guard vraagt `GET /auth/me`; de proxy zou de cookienaam van de backend moeten kennen. De echte beveiliging blijft de 401 van de backend.
- Route `app/login` in plaats van route-groep `app/(login)`: de bestaande schermen hoefden zo niet te verhuizen.
- Endpoints `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` zijn een aanname tot de backend er is (Issam).

## Bewijs
- Levi: scherm + Zustand-store + test (FAD 2/3), log (DEV 3)
- Issam: hashing + sessie + 401-tests in pytest (BSD 4), log (DEV 3)
