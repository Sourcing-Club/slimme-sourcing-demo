# Slimme Sourcing

Upload een volledige vacaturetekst. De AI maakt er een zoekplan van, met functietitels in alle Europese talen, eisen, wensen en zoekvragen per bron. Daarna zoekt de tool in heel Europa naar kandidaten en beoordeelt ze. Jij keurt goed of af en exporteert naar Word. Er wordt nooit automatisch iets verstuurd.

## Starten

Je hebt nodig: **Python 3.10+** en **Node.js 20+**.

- **Windows:** dubbelklik op `start.bat`.
- **Handmatig:** `python backend/run.py` en in een tweede terminal `cd frontend && npm run dev`. Open daarna http://localhost:3000.

Kopieer `.env.example` naar `.env` en vul je sleutels in. Bij het starten laat de backend zien welke bronnen en welk AI-model actief zijn.

## Inloggen

Met Microsoft Entra ID logt iedereen in met zijn of haar NVWA-account. Zet `ENTRA_TENANT_ID`, `ENTRA_CLIENT_ID` en `ENTRA_CLIENT_SECRET` in `.env`. Zonder die instellingen werkt de tool zonder inloggen; dat is alleen bedoeld voor lokaal gebruik. Wat je van IT nodig hebt, een mail om het aan te vragen en de oplossingen bij foutmeldingen staan in [ENTRA-ID.md](ENTRA-ID.md).

## Bronnen

| Bron | Standaard | Wat | Sleutel |
|---|---|---|---|
| **LinkedIn (via zoekmachine)** | aan | Openbare LinkedIn-profielen via zoekresultaten ("X-ray"). LinkedIn zelf wordt niet bezocht. | Eén van `SERPER_API_KEY` (aanrader), `BRAVE_API_KEY` of `LINKUP_API_KEY` |
| **OpenAlex** | uit | Auteurs van recente vakpublicaties, aangevuld met hun ORCID-profiel. Alleen zinvol voor onderzoeksfuncties. | Geen (optioneel `OPENALEX_API_KEY`) |
| **ORCID** | uit | Zelf aangemaakte profielen van onderzoekers en specialisten | Geen |
| **GitHub** | uit | Ontwikkelaars en dataspecialisten; alleen bij technische vacatures | Optioneel `GITHUB_TOKEN` (zonder token max. 50 profielen per uur) |

Bronnen die standaard uit staan, zet je per zoekopdracht aan. Alle gekozen bronnen zoeken tegelijk. Dezelfde persoon in meerdere bronnen wordt samengevoegd. Kandidaten worden beoordeeld terwijl er nog gezocht wordt.

LinkedIn zoekt eerst met de zoekvragen uit het zoekplan. Landen waar de gevraagde werktaal gesproken wordt, komen eerst. Is het maximum dan nog niet bereikt, dan zoekt de tool breder: per land met de Engelse functietitels, daarna met elke functietitel apart. Elke resultaatpagina (10 profielen) kost één Serper-zoekvraag.

Een bron toevoegen: maak een bestand in `backend/sourcing/bronnen/` met een subklasse van `Bron` (zie `basis.py`) en importeer het in `bronnen/__init__.py`.

## AI en kosten

- **Zoekplan** (één keer per vacature): `OPENAI_MODEL_SLIM`, standaard `gpt-5.5`.
- **Kandidaten beoordelen** (per kandidaat): `OPENAI_MODEL`, standaard `gpt-5.4-mini`, zonder "nadenken" (`AI_DENKWERK=none`). Kost ongeveer 800 tokens in en 250 uit per kandidaat.
- **Tweede ronde voor de top:** als alle kandidaten beoordeeld zijn, beoordeelt `OPENAI_MODEL_SLIM` de beste `AI_TOPLIJST` kandidaten (standaard 100, score 50+) opnieuw, met de hele vacaturetekst. Dat model is strenger en preciezer. Komen er daarna nog niet gecontroleerde kandidaten in de top, dan volgt een extra ronde (samen hooguit 2× `AI_TOPLIJST`). `AI_TOPLIJST=0` zet dit uit.
- **Werktaal:** vraagt de vacature een andere taal dan Engels, dan gaan er 15 punten af als niets in het profiel op die taal wijst (land, opleiding, werkgever). Dat gebeurt in de code, zodat beide modellen het even zwaar wegen. De kandidaat ziet dit terug als extra eis "Werktaal".
- **Zoeken met AI in de resultaten:** boven de kandidatenlijst stel je een vrije vraag ("wie werkt bij een overheid en kent SAS?"). `OPENAI_MODEL_SLIM` leest de beste 50 tot 500 kandidaten (zonder namen, zonder afgewezen kandidaten) en de lijst toont alleen wie past, met uitleg. Eén verzoek per 100 kandidaten.
- **Benaderingsmail:** eerst een gratis sjabloon. Een persoonlijke AI-mail maak je alleen voor kandidaten die je echt wilt benaderen ("Persoonlijk maken met AI").
- **Zoekdiepte:** Grondig (± 150 per bron) is de standaard. Snel is goedkoper; Maximaal vindt meer, maar kost evenredig meer.
- Krijg je rate-limit-fouten (HTTP 429)? Zet `AI_PARALLEL` lager. De tool wacht en probeert het zelf opnieuw.

Mistral, OpenRouter of een lokaal model via Ollama kan ook (zie `.env.example`). Met `ALLEEN_EU=true` worden aanbieders buiten de EU geblokkeerd.

## Privacy

- Alleen openbare gegevens via officiële API's en zoekmachines.
- Naar het AI-model gaan alleen de vacature en per kandidaat beroepsgegevens. Geen achternaam en geen e-mailadres.
- Elke mail noemt eerlijk waar je iemand vond (art. 14 AVG).
- Zoekopdrachten worden na `BEWAARTERMIJN_DAGEN` (standaard 30) automatisch verwijderd.
- Laat voor gebruik in productie een DPIA uitvoeren en controleer de voorwaarden van elke bron en AI-aanbieder.

## Mappen

```
backend/
  run.py                start de API (http://127.0.0.1:8000/docs)
  config.py             instellingen uit .env
  sourcing/
    app.py              API-endpoints
    inloggen.py         inloggen met Microsoft Entra ID (MSAL) en sessies
    vacature.py         tekst uit PDF/Word/HTML/link halen
    zoekplan.py         het zoekplan (+ terugval zonder AI)
    ai.py               zoekplan, beoordelen, mail
    scraper.py          de zoekmotor: bronnen parallel, samenvoegen, beoordelen
    bronnen/            één bestand per bron
    landen.py           39 Europese landen
    scoring.py          regels als er geen AI is
    mail.py, export.py  mailsjablonen en Word-export
frontend/               Next.js-app
```
