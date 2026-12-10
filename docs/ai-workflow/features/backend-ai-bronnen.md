# Featurekaart: Backend · AI-dienst en bronnen koppelen

| | |
|---|---|
| **Issue** | #167 |
| **Eigenaar** | Issam |
| **Leeruitkomsten** | `BSD 4` `DEV 3` |
| **Hangt af van** | backend-skelet, toegang tot onze Open WebUI |
| **Ontwerp** | AOE §4.3, verslag scraping-demo |

## Wat moet het doen
Het taalmodel (via onze eigen Open WebUI) en de bronnen (ORCID, LinkedIn binnen de voorwaarden) aansluiten, veilig en zo dat uitval van één bron het resultaat niet kapotmaakt.

## Acceptatiecriteria
- [ ] Eén Open WebUI-client met time-out en retry; het model is instelbaar via `.env`
- [ ] Modelkeuze in de eerste bouwweek onderbouwd (kwaliteit, snelheid) en vastgelegd in AOE §4.3
- [ ] Naar het model alleen vacature + beroepsgegevens; **geen achternaam, geen e-mail** (test dit)
- [ ] Prompts staan in aparte bestanden, met versie, zodat je ze kunt vergelijken (matchkwaliteit, modeldrift)
- [ ] Output van het model wordt gecontroleerd (schema) voordat hij wordt opgeslagen
- [ ] Bescherming tegen prompt-injectie uit profieltekst (OWASP LLM01): profieltekst als data, niet als instructie
- [ ] Eén bron per bestand met dezelfde interface; uitval van één bron → waarschuwing, andere resultaten blijven
- [ ] LinkedIn alleen binnen de voorwaarden en pas na akkoord privacy officer (#165)
- [ ] pytest met een nep-Open WebUI en nep-bronnen (geen echte netwerkcalls in tests)

## Let op
- Rate limits van bronnen respecteren (wachten bij 429).
- Geen externe AI-diensten toevoegen. Alles lokaal (EU).

## Input voor de AI
- `AGENTS.md`, `01-projectcontext.md`, deze kaart, `docs/referentie/onderzoek-demo-iteratie-1.md`

## Bewijs
- Koppelingen + tests + prompt-injectietest (BSD 4, input voor #172), log (DEV 3)
