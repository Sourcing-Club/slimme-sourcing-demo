# Wat er is gedaan – scraping-demo Slimme Sourcing

Datum: 29 september 2026 · Stageproject NVWA Innovatielab (SP7)

## 1. Doel

We wilden onderzoeken hoe een tool kandidaten kan vinden op een professioneel netwerk, zoals LinkedIn. We scrapen **geen echte site**. Daarom hebben we een nep-netwerk gebouwd dat de belangrijkste onderdelen nabootst, plus een tool die dat nep-netwerk scrapet. Alles moest **binnen de EU** blijven.

## 2. Wat is er gebouwd

**a. Nep-netwerk "ProNetwerk"** (Python, FastAPI)
- 320 verzonnen profielen in 9 EU-landen: dierenartsen, datamensen, managers en "ruis" (andere beroepen).
- Profielen in verschillende talen, net als in het echt. Een Italiaanse dierenarts heet bijvoorbeeld "Veterinario ufficiale", een Duitse "Amtstierarzt".
- Dingen die scrapen lastig maken, net als bij echte sites:
  - Je moet inloggen. Het formulier heeft een CSRF-token.
  - Zoekresultaten staan op meerdere pagina's.
  - Een deel van de vaardigheden laadt pas via een aparte JSON-aanroep. Daarvoor heb je een token uit de pagina nodig.
  - Sommige profielen zijn privé (5%).
  - Er is een rate limit: 90 verzoeken per minuut. Daarboven krijg je HTTP 429.
  - Er is een robots.txt.
- Een **verkeerslog** laat zien hoe de website de scraper ziet.

**b. Nep "EU-Talentpool"** (tweede bron)
- Een cv-databank met een officiële API. Hier staan alleen mensen die zelf toestemming gaven dat werkgevers hen mogen vinden. Er staan geen e-mailadressen in.
- Idee gebaseerd op de EURES-cv-databank van de EU. Zo kunnen we scraping vergelijken met een bron waar mensen zelf voor kozen.

**c. De sourcing-tool** (Python-backend + Next.js-frontend, SQLite)
- De vier schermen uit het ontwerp: nieuwe zoekopdracht, resultaten, beoordelen, export naar Word.
- Extra: een live **scraper-log** en een pagina **Bronnen en EU-check**.

## 3. Hoe werkt de scraper

1. **Zoektermen bepalen.** "Dierenarts" wordt meertalig: `veterinar`, `tierarzt`, `weterynar`, enzovoort. Met AI doet het taalmodel dit.
2. **EU-Talentpool doorzoeken** via de API.
3. **robots.txt lezen.** Stoppen als de bot niet welkom is.
4. **Inloggen.** Het CSRF-token uit het formulier halen en het sessiecookie bewaren.
5. **Zoekpagina's lezen** per zoekterm en land. De knop "Volgende" wordt gevolgd.
6. **Profielen ophalen en uitlezen** (HTML parsen met BeautifulSoup). Vaardigheden komen via de JSON-aanroep.
7. **Dubbelingen samenvoegen.** Staat iemand in beide bronnen (zelfde naam, land en functie)? Dan wordt het één kandidaat.
8. **Beoordelen.** Per harde eis komt er een status (Voldaan / Deels / Onbekend / Niet voldaan) met uitleg, plus een score en een concept-mail.

Beleefd scrapen:
- De scraper gebruikt een eerlijke user-agent (`SlimmeSourcingBot`).
- Tussen verzoeken zit een willekeurige pauze.
- Bij een 429 wacht de scraper zo lang als de site vraagt en gaat hij daarna vanzelf langzamer.
- Hij mag alleen `localhost` benaderen. Dat staat vast in de code.

## 4. Keuzes om alles binnen de EU te houden

| Onderwerp | Keuze | Waarom |
|---|---|---|
| Taalmodel | **Mistral AI** (Frankrijk) of **Ollama** (lokaal). OpenAI is geblokkeerd zolang `ALLEEN_EU=true`. | OpenAI is een Amerikaans bedrijf, ook met EU-dataopslag. Bij Ollama verlaat de data de computer niet. |
| OpenRouter | Mag, maar telt alleen als EU via `eu.openrouter.ai` (`OPENROUTER_EU=true`, Business-abonnement). Altijd meegestuurd: alleen Mistral als aanbieder, zero data retention, geen training, geen uitwijk. | OpenRouter is een Amerikaans bedrijf. Via gewone OpenRouter gaan verzoeken door servers buiten de EU, ook als het model zelf van Mistral is. |
| Wat gaat naar de AI | Alleen voornaam en beroepsgegevens. Geen achternaam, geen e-mail. | Dataminimalisatie (AVG) |
| Zonder AI | Vaste regels met uitleg | Werkt altijd, is uitlegbaar en zo te vergelijken met AI |
| Lettertypen | Lokaal meegeleverd (@fontsource) in plaats van Google Fonts | Google Fonts stuurt IP-adressen naar Google (VS) |
| Next.js-telemetrie | Uit in de startscripts | Anders gaan er gebruiksgegevens naar Vercel (VS) |
| Opslag | SQLite op de eigen computer | Geen cloud nodig |
| Bewaartermijn | Na 30 dagen automatisch verwijderd. Handmatig verwijderen kan ook. | AVG: niet langer bewaren dan nodig |
| Word-export | Standaard geanonimiseerd | Veilig om te delen |
| Beslissing | Een mens keurt goed of af. Er wordt niets automatisch verstuurd. | AI-verordening: menselijk toezicht |

## 5. Bevindingen uit de testruns

Testrun "Dierenarts keuringen", 4 landen, max. 40 per bron, beide bronnen:
- **EU-Talentpool (API):** 12 verzoeken leverden 38 kandidaten op, dus ongeveer 0,3 verzoek per kandidaat.
- **ProNetwerk (scraping):** 86 verzoeken leverden 40 profielen op, dus ruim 2 verzoeken per profiel (zoekpagina's, profielpagina en JSON-aanroep).
- 24 personen stonden in **beide** bronnen. Na samenvoegen bleven er 54 unieke kandidaten over.
- De website herkende de scraper **meteen** in de verkeerslog: bot-achtige user-agent en hoog tempo.

Testrun zonder vertraging (150 profielen): de scraper liep tegen de rate limit aan. Na de 429 wachtte hij 59 seconden (`Retry-After`), zette de vertraging op 700 ms en maakte de run daarna zonder fouten af.

Wat opviel:
- **Talen zijn het grootste probleem zonder AI.** Een Nederlandse eis ("ervaring met keuringen") moet passen op een Italiaans of Engels profiel. De regels lossen dit op met een lijst synoniemen. Die lijst moet je voor elk vakgebied opnieuw maken. Een taalmodel doet dit vanzelf.
- **Scraping is kwetsbaar.** De parser zoekt naar vaste HTML-namen (zoals `entity-result__title`). Verandert de site die, dan werkt de scraper niet meer. De API heeft dat probleem niet.
- **Namen zijn niet uniek.** In de testdata heten verschillende mensen hetzelfde. Samenvoegen op alleen naam gaat dus fout. Daarom kijken we ook naar land en functie. Dat is nog steeds niet waterdicht.
- **Privéprofielen** leveren bijna niets op. De tool geeft ze een lage score in plaats van te gaan gokken.

## 6. Scraping of API met toestemming?

| | API met toestemming | Scraping |
|---|---|---|
| AVG-grondslag | Toestemming van de kandidaat | Hooguit gerechtvaardigd belang; lastig te onderbouwen |
| Informeren (art. 14 AVG) | Geregeld via het platform | Moet je zelf doen |
| Gebruiksvoorwaarden | Toegestaan | Vaak verboden (ook bij LinkedIn) |
| Onderhoud | Laag | Hoog: breekt bij elke wijziging aan de site |
| Bereik | Alleen mensen die actief zoeken | Ook mensen die niet actief zoeken |

**Advies voor de PoC:** begin met bronnen waar kandidaten zelf voor kozen. Denk aan de EURES-cv-databank en openbare beroepsregisters. Gebruik scraping van gesloten netwerken niet in productie.

## 7. Echte EU-opties (buiten de demo)

- **EURES-cv-databank** (Europese Commissie). Werkgevers kunnen gratis een account maken en zoeken in meer dan 1 miljoen cv's van mensen die gevonden willen worden. Op de website staat geen API genoemd; dat moet nog uitgezocht worden. https://eures.europa.eu/employers_en
- **Linkup** (Frankrijk). Een zoek-API voor AI met EU-hosting, zero data retention en een verwerkersovereenkomst. Dit is een EU-alternatief voor **Parallel** (VS). https://www.linkup.so
- **Mistral AI** (Frankrijk). Een taalmodel via API, gehost in de EU.
- **Ollama**. Open taalmodellen lokaal draaien, zonder dat data weggaat.
- **OpenRouter** (VS). Eén sleutel voor veel modellen. Met in-region routing (`eu.openrouter.ai`) worden verzoeken alleen in de EU ontsleuteld en alleen naar EU-aanbieders gestuurd. Dit kan vanaf een Business-abonnement. https://openrouter.ai/docs/guides/features/sovereign-ai
- **Parallel Search** (VS) is technisch sterk en goedkoop. Maar het is een Amerikaans bedrijf en op de pagina staat niets over EU-dataopslag. Daarom is het niet gekozen.

Bij elke echte leverancier moet je nog zelf de voorwaarden, de verwerkersovereenkomst en de DPIA controleren.

## 8. Echte bron: OpenAlex + ORCID

Na de testruns hebben we één echte bron toegevoegd, zonder scraping. **OpenAlex** is een open database met publicaties en auteurs (non-profit, CC0-data). **ORCID** is een register waarin onderzoekers zelf hun profiel bijhouden. Beide hebben een officiële, gratis API.

Hoe het werkt: publicaties zoeken op onderwerp en land, dan de auteursprofielen en (als die er is) het ORCID-record ophalen. Proefrun "Dierenarts keuringen", Nederland en België, 8 profielen: 10 API-verzoeken, 8 echte kandidaten, 5 met ORCID-record.

Wat opviel:
- **Bereik is smal.** Je vindt alleen mensen die publiceren: onderzoekers, beleidsadviseurs, risicobeoordelaars. Dierenartsen die keuringen doen in een slachthuis publiceren zelden. Voor die doelgroep blijft een cv-databank met toestemming (EURES, werk.nl) de betere bron.
- **Ook eigen medewerkers.** Bij voedselveiligheid in Nederland vind je al snel NVWA-collega's (bijvoorbeeld van BuRO). Een filter op de eigen organisatie is dan handig.
- **ORCID maakt het verschil.** Zonder ORCID weet je alleen de instelling ("Onderzoeker bij ..."). Met ORCID heb je echte functietitels en opleidingen.
- **Rate limit.** Anoniem zoeken bij OpenAlex werd bij drukte meerdere keren afgeremd (429, ~35 s). De motor wachtte netjes; met een gratis sleutel gebeurt dit niet.
- **AVG blijft gelden.** Openbaar is niet vrij te gebruiken. We slaan geen e-mailadressen op, zetten 'open voor werk' niet aan, en de concept-mail noemt de bron. Voor echt gebruik is een DPIA nodig.

## 9. Beperkingen van de demo

- De data is verzonnen en schoner dan in het echt.
- Het nep-netwerk heeft geen echte anti-botmaatregelen zoals CAPTCHA's of browser-fingerprinting.
- De regelgebaseerde scores zijn grof. Veel sterke kandidaten krijgen een score van rond de 100%.
- Het AI-pad is getest met nagebootste Ollama- en OpenRouter-servers, nog niet met een echt model. Test dit met je eigen sleutel.
