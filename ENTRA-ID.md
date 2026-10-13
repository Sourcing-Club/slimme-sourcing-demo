# Inloggen met Microsoft Entra ID

Staat Entra ID in `.env`, dan moet iedereen eerst inloggen met zijn of haar NVWA-account. Zonder die instellingen werkt de tool zoals eerst, zonder inloggen. Dat is alleen bedoeld voor lokaal gebruik.

## Hoe het werkt

- Standaard OpenID Connect-login: authorization code flow met PKCE en `response_mode=form_post`, via MSAL, Microsofts eigen Python-bibliotheek.
- De backend is een *confidential client*: hij wisselt de code zelf in met een client secret (of certificaat). Het secret komt nooit in de browser.
- De tool krijgt alleen **naam, e-mailadres en de vaste gebruikers-ID** (`oid`). Hij krijgt geen toegang tot mail, agenda, bestanden of andere Microsoft Graph-gegevens.
- Tokens van Microsoft worden **niet bewaard**. Na het inloggen maakt de backend een eigen sessie: een willekeurige cookie (HttpOnly, SameSite=Lax) die na 8 uur verloopt (`SESSIE_UREN`). In de database staat alleen een hash van die cookie.
- De backend controleert ook of het account bij de eigen tenant hoort (`tid`). Verzoeken die iets wijzigen en van een andere website komen, worden geweigerd.
- **Uitloggen** logt je alleen uit Slimme Sourcing. Je Microsoft-account op de laptop blijft ingelogd.
- Wie er in mag, regelt IT in Entra ID ("Toewijzing vereist" plus een groep). Daarvoor is geen code nodig.

## Wat we van IT nodig hebben

**1. Een app-registratie in de NVWA-tenant**

| Instelling | Waarde |
|---|---|
| Naam | Slimme Sourcing (PoC Innovatielab) |
| Ondersteunde accounttypen | Alleen accounts in deze organisatiemap (single tenant) |
| Platform | **Web** (niet SPA) |
| Redirect-URI | `http://localhost:3000/api/auth/callback` |
| Implicit grant (ID-tokens, toegangstokens) | Uit |
| Public client flows toestaan | Nee |

**2. Een client secret** dat maximaal 6 maanden geldig is. Een certificaat kan ook, als het beleid dat voorschrijft (zie hieronder).

**3. API-rechten:** alleen Microsoft Graph, *gedelegeerd*: `openid`, `profile` en `email`, met **admin consent**. `User.Read` (staat er standaard bij) en applicatierechten zijn niet nodig.

**4. Enterprise application:** zet "Toewijzing vereist" aan en wijs een groep of personen toe. Alleen zij kunnen dan inloggen.

**5. Conditional Access:** het bestaande beleid (MFA, beheerd apparaat) mag gewoon gelden. De tool hoeft daar niets voor te doen.

### Wat je terugkrijgt

1. **Directory (tenant) ID**
2. **Application (client) ID**
3. De **waarde** van het client secret (dus niet de Secret ID) en de vervaldatum, via een veilige weg en niet in een gewone mail.

## Instellen

Zet in `.env`:

```
ENTRA_TENANT_ID=<Directory (tenant) ID>
ENTRA_CLIENT_ID=<Application (client) ID>
ENTRA_CLIENT_SECRET=<waarde van het secret>
```

Herstart de backend. Bij het starten staat er `Inloggen : Microsoft Entra ID, tenant ...`. Bij **Bronnen en instellingen** zie je de status en de redirect-URI.

Open de tool via **http://localhost:3000**, niet via 127.0.0.1. De redirect-URI moet precies kloppen.

Krijg je een certificaat in plaats van een secret? Laat `ENTRA_CLIENT_SECRET` dan leeg en zet:

```
ENTRA_CERTIFICAAT=C:\pad\naar\slimme-sourcing.pfx     # of een .pem met private key én certificaat
ENTRA_CERTIFICAAT_WACHTWOORD=                        # alleen als het bestand een wachtwoord heeft
```

Het secret of certificaat geeft toegang tot de app-registratie. Deel `.env` dus niet en zet het niet in git.

## Later: op een server

Vraag een extra redirect-URI aan, bijvoorbeeld `https://slimme-sourcing.<domein>/api/auth/callback`, en zet die in `ENTRA_REDIRECT_URI`. Met https krijgen de cookies automatisch de vlag `Secure`.

## Problemen

| Melding | Oorzaak |
|---|---|
| AADSTS50011 (redirect URI mismatch) | De redirect-URI in Entra wijkt af. Let op `localhost` of `127.0.0.1`, de poort en `http`/`https`. |
| AADSTS50105 | Je account is niet toegewezen aan de applicatie. |
| AADSTS65001 of "Goedkeuring van beheerder nodig" | Er is nog geen admin consent gegeven. |
| AADSTS7000215 | Verkeerd secret. Vaak is de Secret ID gebruikt in plaats van de waarde. |
| AADSTS7000222 | Het secret is verlopen. |
| AADSTS700016 | Client ID en tenant passen niet bij elkaar. |

## Mail aan IT (sjabloon)

Vul de velden tussen [ ] in.

**Onderwerp:** App-registratie in Entra ID voor Slimme Sourcing (Innovatielab)

```
Hoi [naam],

Ik loop stage bij het Innovatielab en bouw daar Slimme Sourcing, een proof of concept waarmee recruiters op basis van een vacaturetekst kandidaten kunnen vinden. Het draait nu nog lokaal op mijn laptop. Ik wil dat je er alleen met je NVWA-account in kunt (SSO via Entra ID), en daarvoor heb ik een app-registratie nodig. Kunnen jullie die voor me aanmaken?

Dit zijn de instellingen:
- Naam: Slimme Sourcing (PoC Innovatielab)
- Accounttype: alleen de NVWA-tenant (single tenant)
- Platform: Web, met redirect-URI http://localhost:3000/api/auth/callback
- Implicit grant en public client flows: uit
- API-rechten: Microsoft Graph, gedelegeerd: openid, profile en email, met admin consent (User.Read is niet nodig)
- Eén client secret, 6 maanden geldig (een certificaat mag ook, als jullie dat liever hebben)
- Enterprise application: "Toewijzing vereist" aan, met toegang voor [groep of namen]

Wat ik terug nodig heb: de tenant ID, de client ID en de waarde van het secret. Dat secret liever niet via een gewone mail.

Even over de beveiliging: het is de standaard OpenID Connect-login (authorization code flow met PKCE, via MSAL). De tool krijgt alleen naam, e-mailadres en gebruikers-ID, dus geen toegang tot mail, agenda of bestanden. Tokens worden niet bewaard en een sessie verloopt na 8 uur. Jullie MFA- en Conditional Access-beleid kan gewoon blijven gelden.

Als het makkelijker is, mag je mij ook eigenaar maken van de app-registratie. Dan houd ik de redirect-URI en het secret zelf bij. Moet dit via een formulier, of heb je nog vragen? Laat het maar weten! Mijn begeleider is [naam begeleider].

Alvast bedankt!

Groetjes,
[Naam]
```
