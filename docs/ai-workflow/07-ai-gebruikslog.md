# 07 · AI-gebruikslog (#188)

Het log is **het bewijs** voor alle AI-indicatoren: FAD 6 en AIC 6 (Joran), DEV 1–6 (Levi en Issam). Zonder log geen bewijs.

## Waar

Eén bestand per persoon in [`docs/ai-log/`](../ai-log/): `joran.md`, `levi.md`, `issam.md`.
Nieuwste bovenaan. Grote prompts of output (> 30 regels) als los bestand in `docs/ai-log/bijlagen/` en ernaar linken.

## Wanneer

Na **elke** bouwsessie met AI. Ook als het mislukte. Een sessie = één taak of stap, meestal 15–90 minuten.

## Format per sessie

```markdown
### 2026-11-03 · #160 Scherm 5 beoordelen · stap 3 (bouwen)
- **Fase:** eisen | ontwerp | code | test | uitrol/monitoring | review | advies
- **Indicator:** FAD 6 / DEV 3 / …
- **Tool + model:** <bijv. Claude Code, Copilot> · <model> · <instellingen als relevant>
- **Context meegegeven:** AGENTS.md, 01-projectcontext, kaart scherm-5, <bestanden>
- **Prompt:** P3 Bouwen, stap 3 (+ eigen toevoeging: "…")
- **Output:** wat de AI maakte (kort) · PR #…
- **Overgenomen:** …
- **Aangepast:** wat en **waarom**
- **Afgewezen:** wat en **waarom** (bijv. verzonnen package, XSS-risico, tegen AOE in)
- **Fouten van de AI:** …
- **Gecontroleerd met:** tests / axe / handmatig / review van <naam>
- **Tijd:** ± … min (schatting zonder AI: ± … min)
- **Les:** één zin. Leidde dit tot een aanpassing in AGENTS.md of een prompt? Link de PR.
```

## Regels

- **Eerlijk.** Ook wat niet werkte. Dat maakt je reflectie (#180) sterk.
- **Geen persoonsgegevens of geheimen** in het log.
- **Link in het issue.** Zet in een reactie op het issue een link naar je logregel. Zo vindt de beoordelaar het bewijs bij de taak.
- **Prompt P9** helpt met een eerste versie, maar jij vult "aangepast", "afgewezen" en "les" zelf in. De AI weet niet wat jij daarna deed.

## Na elke sprint (10 minuten)

Kijk samen naar de logs en beantwoord:
1. Waar hielp AI het meest, waar het minst?
2. Welke fout kwam vaker terug? → regel toevoegen aan `AGENTS.md` of een prompt verbeteren.
3. Hoeveel tijd scheelde het (ruwe schatting)?

Zet de antwoorden in de sprintreview (#187). Dit is input voor DVO 4 (proces verbeteren), DEV 6 en AIC 6.
