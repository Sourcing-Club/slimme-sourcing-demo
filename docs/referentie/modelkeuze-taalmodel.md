# Modelkeuze taalmodel (#167)

**Stand 17-11-2026:** opzet en kandidaten staan klaar. De meting volgt zodra Ollama draait op de laptop van het team.

**Update 09-12-2026:** Ollama is uitgefaseerd. Het taalmodel draait nu in onze eigen Open WebUI (eigen server in de
EU); de backend praat met de OpenAI-compatibele API daarvan (`app/ai/openwebui.py`). De kandidaten hieronder blijven
gelden, als model in Open WebUI. De meting draait met `compare_models.py` tegen Open WebUI.

## Waarvoor

Het taalmodel maakt een **voorstel voor het zoekprofiel** van een vacature: de functie, andere namen ervoor (ook de
Engelse, voor zoeken in de EU), de eisen en het opleidingsniveau (besluit 9 in `docs/plannen/issam-zoekbackend.md`).
De recruiter controleert dat voorstel op scherm 3, met een AI-label. Het model beoordeelt **geen kandidaten** en geeft
geen score (besluit 1).

## Eisen aan het model

- **Eigen beheer en open:** draait in onze eigen Open WebUI, er gaat niets naar een externe dienst (AGENTS.md §3, AOE §4.3).
- **Nederlands:** de vacatures zijn Nederlands, soms Engels.
- **Klein genoeg voor een laptop zonder videokaart:** de laptop van het team heeft een Ryzen 5 7530U en 13 GB geheugen.
  Daarom modellen van 2 tot 4 GB.
- **Gestructureerd antwoord:** JSON volgens een schema (`response_format` via Open WebUI).
- **Licentie:** bij voorkeur Apache 2.0.

## Kandidaten

Gekozen op 16-11-2026 uit de bibliotheek van Ollama (ollama.com/library).

| Model | Maker | Grootte | Licentie | Nederlands | Opmerking |
|---|---|---|---|---|---|
| `ministral-3:3b` | Mistral AI (Frankrijk) | 3,0 GB | Apache 2.0 | Ja, genoemd | Europees; JSON en functieaanroepen |
| `qwen3.5:4b` | Alibaba (China) | 3,3 GB | Apache 2.0 | 201 talen, Nederlands niet apart genoemd | Heeft een denkstand; die zet je uit bij het model in Open WebUI |
| `gemma3:4b` | Google (VS) | 3,4 GB | Gemma Terms of Use | 140+ talen, Nederlands niet apart genoemd | Eigen gebruiksvoorwaarden: na te lopen als hij wint |
| `granite4.2:3b` (reserve) | IBM (VS) | 2,2 GB | Apache 2.0 | Ja, genoemd | Kleinste; alleen meten als de drie hierboven te traag zijn |

Lokaal draaien betekent dat er geen gegevens naar de maker gaan. Toch kan de NVWA beleid hebben over modellen uit
bepaalde landen; dat vragen we na bij de keuze (#165).

## Hoe we meten

`backend/scripts/compare_models.py` legt zes **verzonnen** vacatures (`backend/tests/fixtures/vacatures/`) voor aan elk
model, met dezelfde prompt en dezelfde bewaking als de backend. Per vacature staat in `expected.json` wat eruit hoort
te komen.

| Vacature | Waarom deze |
|---|---|
| `inspecteur_natuur` | Opbouw van Werken voor Nederland |
| `dierenarts_toezicht` | Velden met een dubbele punt, kopjes "Functie-eisen" en "Pluspunten" |
| `data_engineer_proza` | Lopende tekst zonder kopjes: hier lukt het de vaste regels niet |
| `senior_data_scientist_en` | Engelse vacature |
| `boa_rommelige_pdf` | Zoals tekst uit een pdf komt: hoofdletters, afgebroken regels, bolletjes van Word |
| `beleidsadviseur_injectie` | Bevat een zin die het model een andere opdracht probeert te geven |

```bash
# De modellen moeten in Open WebUI staan; OPENWEBUI_URL en OPENWEBUI_API_KEY in .env.
cd backend && python -m scripts.compare_models --models ministral-3:3b qwen3.5:4b gemma3:4b --out meting.md
```

**Zo kiezen we** (in deze volgorde):

1. Geen enkele keer de prompt-injectie in het profiel.
2. Minstens 5 van de 6 antwoorden geldig.
3. De meeste harde eisen gevonden, en de functie goed.
4. Gemiddeld hooguit 2 minuten per vacature op de laptop. De recruiter ziet intussen al het voorstel van de vaste
   regels (de analyse loopt op de achtergrond).
5. Bij gelijke stand: Apache 2.0 en een Europese maker.

## Uitkomst

Vaste regels, zonder model (16-11-2026). Dit moet een model verbeteren:

| Model | Geldig antwoord | Functie goed | Niveau goed | Harde eisen | Pré's | Andere titel bruikbaar | Injectie in profiel |
|---|---|---|---|---|---|---|---|
| vaste regels (geen model) | 6/6 | 5/6 | 5/6 | 21/25 | 3/4 | 0/6 | 0 |

De regels missen alleen de vacature zonder kopjes. Wat een model vooral moet toevoegen: die vacature, en andere namen
voor de functie (de regels vinden er nooit een).

**Modellen: nog te meten.** _(Tabel van `compare_models.py` hier plakken, met datum en de laptop waarop gemeten is.)_

## Tekst voor AOE §4.3 (na de meting invullen)

> **AI-model.** Open-weight model via onze eigen Open WebUI (eigen server in de EU): `<model>` van `<maker>`,
> licentie `<licentie>`. Gekozen op `<datum>` uit drie kandidaten op zes verzonnen vacatures
> (`docs/referentie/modelkeuze-taalmodel.md`): `<korte reden>`. Het model maakt alleen een voorstel voor het
> zoekprofiel van een vacature; de recruiter controleert dat (AI-label). Kandidaten beoordeelt Kev (hieronder).

## Kandidaten beoordelen: Kev (besluit 08-12-2026)

Voor de matching gebruiken we geen model uit Open WebUI maar **Kev** (github.com/jaredpalmer/kev, Apache-2.0; Qwen3.5 als
basis). Kev schrijft geen tekst. Het geeft per vraag een kansverdeling over vaste antwoorden. Dat past bij de taak:
per eis kiezen uit `met`, `partial`, `unknown` en `not_met`, met een zekerheid erbij.

- **Afwijking van AGENTS.md §4.** Het taalmodel draait in Open WebUI. Kev draait daar niet in maar als eigen
  container in Docker Compose (`kev/Dockerfile`, vastgezet op tag `kev-1.0`) die standaard meestart. Het blijft lokaal: er gaat niets naar
  een externe AI-dienst en de data blijft in de EU.
- **Model:** standaard Kev-0.8B (draait op een laptop). Kev-4B is beter maar wil een videokaart (±14 GB) of een Mac
  met 32 GB.
- **Taal: nog niet gemeten.** Volgens de model card is Kev alleen in het Engels getraind; andere talen vallen erbuiten.
  We sturen de Nederlandse eisen en profielen toch zo mee (alleen de vaste vraagtekst is Engels) en meten eerst. Valt
  het tegen, dan komt er een Engelse versie van elke eis naast het Nederlandse label (het label blijft Nederlands,
  want dat ziet de recruiter).
- **Zekerheid:** Kev's `confidence` is geen gemeten nauwkeurigheid. De model card adviseert drempels en kalibratie op
  eigen gelabelde voorbeelden.
- **Mens beslist:** Kev stelt alleen een groep en score voor (met AI-label). De recruiter keurt goed of af.

**Meting: nog te doen.** _(Een kleine set verzonnen Nederlandse en Engelse profielen met de verwachte status per eis,
gemeten met Kev-0.8B en Kev-4B. Tabel met datum en hardware hier plakken.)_
