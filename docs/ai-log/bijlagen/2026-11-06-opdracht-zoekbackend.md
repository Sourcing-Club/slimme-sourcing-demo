# Bijlage · opdracht voor de zoekbackend (06-11-2026)

De prompt waarmee de eerste sessie begon, letterlijk overgenomen. Hoort bij de logregel van 2026-11-06 in
[issam.md](../issam.md). Er staan geen sleutels in: alleen de namen van de instellingen.

````text
OPDRACHT VOOR CLAUDE CODE: KANDIDATEN-ZOEKBACKEND (NVWA)
=========================================================

Mappen in deze werkmap:
  frontend/   bestaande frontend (bepaalt wat de API moet bieden)
  backend/    hier komt de backend-code


1. DOEL
-------
Ik heb een aantal losse Python-scrapers gemaakt die openbare kandidaatprofielen zoeken voor
werving bij de NVWA (Nederlandse Voedsel- en Warenautoriteit), o.a. voor inspecteur natuur,
groene boa, toezichthouder en dierenarts. Ik wil die scrapers in één backend (Python, FastAPI)
zetten, zodat ze allemaal via één search API met instellingen aan te roepen zijn. De frontend in de map
frontend/ roept die API aan. Bouw de backend in de map backend/.

Twee bronnen bepalen hoe het eruit komt te zien:
- DE BESTAANDE SCRAPERS zijn het voorbeeld voor de bronnen: hoe er gezocht wordt, welke
  zoekopties er zijn, hoe resultaten worden verwerkt en welke velden eruit komen. Neem hun
  werkwijze over in plaats van iets nieuws te bedenken. Wat een script nu kan (opties, filters,
  velden), moet de backend ook kunnen.
- DE FRONTEND (map frontend/) bepaalt de API: welke endpoints, velden, filters, paginering, exports
  en foutmeldingen nodig zijn.

Begin daarom zo:
1. Lees de bestaande scrapers (sectie 2) en vat per scraper samen: opties, zoeklogica, uitvoervelden.
2. Bekijk de map frontend/ en maak een lijst van wat de frontend van de API verwacht.
3. Leg mij een kort voorstel voor: hoe de scrapers achter één API komen en hoe dat aansluit op de
   frontend. Pas daarna bouwen.


2. DE BESTAANDE SCRAPERS (VOORBEELD)
-----------------------------------
Map: ~/Documents/NVWA/

27-okt/github_zoeken.py   GitHub-gebruikers via de officiële GitHub API.
27-okt/orcid_zoeken.py    Onderzoekers via de ORCID Public API (Lucene-zoekopdrachten).
2-nov/linkedin_zoeken.py  LinkedIn "X-ray"-zoekopdracht (zoals recruitin.net) via een zoekmachine:
                          eigen SearXNG, Serper of Brave. Bezoekt LinkedIn zelf niet.
2-nov/exa_zoeken.py       Exa AI-zoekmachine, categorie "people", zoeken in gewone taal.
2-nov/linkedin_xray.html  Zoekformulier + bladwijzer die resultaten uit de browser van de gebruiker
                          haalt. Mogelijk voorbeeld voor een import-functie in de backend.
2-nov/kandidaten_bulk.py  Hoort zelf niet in de backend, maar laat zien hoe resultaten van meerdere
                          bronnen worden samengevoegd en ontdubbeld. Gebruik dat als voorbeeld.
2-nov/searxng/            Werkende SearXNG-installatie (Docker) die linkedin_zoeken.py gebruikt.
27-okt/activiteiten.txt   Achtergrond: welke bronnen zijn onderzocht en waarom.
2-nov/.env, 27-okt/.env   Sleutels (GITHUB_TOKEN, EXA_KEY, SEARXNG_URL). Lees nooit de waarden uit.

Kenmerken die terug moeten komen: zelfde zoekopties per bron, zelfde uitvoervelden, CSV-export met
';' en utf-8-sig (opent goed in Excel), duidelijke Nederlandse foutmeldingen (bijv. sleutel ontbreekt,
tegoed op, dienst niet bereikbaar), rustig tempo richting externe diensten.
De scrapers zijn getest; de echte API's van Exa, Serper en Brave zijn nog niet live getest
(SearXNG wel). Controleer bij twijfel de actuele documentatie van de dienst.


3. WAT DE BACKEND MOET KUNNEN
-----------------------------
- Eén zoekverzoek dat naar één of meer bronnen gaat, met per bron eigen instellingen
  (zoals de opties van de scripts nu).
- Bronnen tegelijk aanroepen; een trage of kapotte bron mag de rest niet ophouden. Per bron
  terugmelden of het gelukt is.
- Resultaten van verschillende bronnen samenvoegen en ontdubbelen (zoals kandidaten_bulk.py).
- Meerdere gebruikers tegelijk. Per externe dienst een gedeelde limiet, zodat we niet
  geblokkeerd worden (vooral SearXNG/DuckDuckGo/Bing zijn gevoelig).
- Herhaalde zoekopdrachten uit een cache halen, zodat betaald/gratis tegoed niet dubbel opgaat.
- Export naar CSV.
- Een nieuwe bron toevoegen moet eenvoudig zijn (later mogelijk Tavily of Linkup).


4. MONITORING EN LOGGING
------------------------
- Logs per zoekopdracht en per bron: status, duur, aantal resultaten, kosten. Geen persoonsgegevens
  (namen, profiellinks) in de logs.
- Een auditlog van wie wat heeft gezocht en geëxporteerd, zonder kandidaatgegevens (AVG).
- Een manier om te zien of elke bron nog werkt en hoeveel tegoed er is, en een waarschuwing
  (bijv. Teams-webhook of e-mail) als een bron faalt, het tegoed bijna op is, of een bron opeens
  niets meer teruggeeft.
- Houd het eenvoudig: geen zware monitoringstack in de eerste versie.


5. CI/CD
--------
- CI: linting, tests met opgenomen voorbeeldantwoorden (geen echte API-calls of sleutels in de
  pipeline), controle op gelekte geheimen, controle op kwetsbare packages, Docker build.
- Een nachtelijke rooktest met één kleine echte zoekopdracht per bron, om te merken wanneer een
  bron stuk gaat.
- CD naar test bij merge, naar productie na goedkeuring. Git-platform en hosting zijn nog niet
  bekend; vraag het mij voordat je CD inricht. Houd rekening met de BIO (Baseline Informatiebeveiliging Overheid):
  geen geheimen in code of images.


6. AVG, AI-VERORDENING EN GRENZEN
---------------------------------
- Alleen openbare, professioneel gedeelde gegevens. Resultaten automatisch verwijderen na een
  instelbare bewaartermijn (standaard 4 weken).
- De grondslag (AVG) wordt nog afgestemd met de functionaris gegevensbescherming. Noteer dit als
  open punt; niet zelf invullen.
- AI die kandidaten filtert of beoordeelt valt onder "hoog risico" in de AI-verordening
  (verplichtingen vanaf 2 december 2027). De backend zoekt en verzamelt; hij geeft geen eigen
  geschiktheidsscores. Selectie blijft bij een mens.
- Niet bouwen: ingelogd LinkedIn automatiseren of LinkedIn zelf scrapen, besloten groepen
  (bijv. Facebook) ongemerkt uitlezen, Google-resultatenpagina's direct scrapen, CAPTCHA's of
  bot-detectie omzeilen.
- Achtergrond: de Google Custom Search API is gesloten voor nieuwe klanten (stopt 1 jan 2027) en de
  Google-engine in SearXNG levert vrijwel niets meer; daarom gebruikt SearXNG DuckDuckGo/Bing/Mojeek.


7. WERKWIJZE
------------
- Eerst de samenvatting van de scrapers + de frontend-behoeften + je voorstel aan mij voorleggen.
- Daarna in kleine stappen bouwen, beginnend met de LinkedIn-scraper (SearXNG) en Exa, omdat die
  het meeste opleveren. Daarna ORCID en GitHub.
- Code en meldingen in het Nederlands, zoals in de bestaande scrapers.
- Vraag mij bij keuzes die lastig terug te draaien zijn: hosting, database, en inloggen voor
  gebruikers (nog niet besproken; stel voor wat de frontend nodig heeft, bouw het niet zonder akkoord).
````
