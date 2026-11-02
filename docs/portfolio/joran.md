# Portfolio Joran – bewijsmatrix semester 7

Dit overzicht laat per leeruitkomst zien welk beroepsproduct welke indicator aantoont, waar het bewijs staat en hoe ver het is.
Bijwerken bij elke afgeronde taak, niet achteraf.

**Leeruitkomsten SP7 (3 × 10 EC)**

| Code | Leeruitkomst | Soort |
|---|---|---|
| ITVT-7.1AIP-26 (BIT) | B1 AI-assisted Consultancy | verplicht (AI voor Professionals, toets BIT) |
| ITVT-8.10AD-26 | B4 Adviseren over digitale innovatie | keuze (profiel ICT-consultant) |
| ITVT-8.4FAD-26 | Frontend & App Development | keuze (profiel software developer) |

Projectmanagement (PJM) en Positioneren en Leiderschap (POS) horen volgens de Afstudeernota bij **semester 8**. Bewijs dat nu ontstaat (bord, sprintreviews, Plan van Aanpak) bewaren voor SP8.

**Status:** 🔴 niet gestart · 🟠 bezig of alleen input · 🟢 af, met feedback van de opdrachtgever én reflectie

Een beroepsproduct is pas 🟢 als (1) het product af is, (2) er feedback van de opdrachtgever bij zit (Afstudeernota §5) en (3) er een korte reflectie op staat (Annieke, 2-11-2026).

---

## 1. AI-assisted Consultancy (B1, toets BIT)

Lijn van de producten: AI-impact begrijpen → usecases en waarde → geschiktheid en risico's → advies → stakeholders meenemen → reflectie.

| # | Beroepsproduct | Indicator | Issues | Bewijs nu | Status |
|---|---|---|---|---|---|
| AIC-P1 | AI-impactanalyse van organisatiecontext | 1 | #176, #1 | Interview-inzichten in AOE v1.7 §2.2 | 🟠 |
| AIC-P2 | AI-usecase- en waardeanalyse | 1, deels 2 en 3 | #210, #177 | – | 🔴 |
| AIC-P3 | AI-geschiktheids- en risicoanalyse | 2 | #211, #168, #169, #207, #165 | Scraping-demo §4–6 (EU-keuzes, scraping vs. API) | 🟠 |
| AIC-P4 | Organisatiebreed AI-advies met adoptie- en governanceaanpak | 3, 4, deels 5 | #178, #179 | – | 🔴 |
| AIC-P5 | Stakeholdercommunicatie en adviesverdediging | 5 | #214, #186 | – | 🔴 |
| AIC-P6 | Professionele reflectie op AI-consultancy | 6 | #180, #188, #208 | [AI-log Joran](../ai-log/joran.md) (2 regels, 1 nog half ingevuld) | 🟠 |

**Let op bij AIC:** steeds laten zien wat er *anders* is doordat het om AI gaat (datakwaliteit, bias, foutmarges, uitlegbaarheid, menselijke controle, modeldrift). Een gewone risico- of stakeholderanalyse is niet genoeg.

## 2. Adviseren over digitale innovatie (B4)

| # | Beroepsproduct | Indicator | Issues | Bewijs nu | Status |
|---|---|---|---|---|---|
| AD-P1 | Strategische context- en innovatieanalyse | 1, deels 4 | #176, #3, #1 | Deskresearch (15-10-2026, nog niet in repo), interviews HR | 🟠 |
| AD-P2 | Digitale strategie en waardepropositie | 2 | #212 | – | 🔴 |
| AD-P3 | Advies voor ICT-oplossingen en innovatiekeuzes | 3, deels 5 | #178 | Opties uit scraping-demo §7 | 🔴 |
| AD-P4 | Stakeholder- en organisatie-impactanalyse | 4, 5 | #213, #177, #2 | Validatie met Theo en Simeon (#153), interviews HR | 🟠 |
| AD-P5 | Transitie- en borgingsadvies | 6, deels 5 | #179 | – | 🔴 |

AD-P1 en AIC-P1 mogen in één document, net als AD-P3 en AIC-P4 (Annieke, 2-11-2026). Wel per indicator laten zien welk deel bij welke leeruitkomst hoort.

## 3. Frontend & App Development

| Indicator | Wat de BF vraagt (niveau 'goed') | Issues | Bewijs nu | Status |
|---|---|---|---|---|
| FAD 1 | Doelgroep en context analyseren, uitgebreide frontend-architectuur en UI, cross-platform (web + mobiel) | #215, #1, #11, #14, #15, #153, #183 | AOE v1.7 (H2, H6, H7, Bijlage A wireframes), validatie §6.2 | 🟠 |
| FAD 2 | Bouwen met frameworks en herbruikbare componenten, modulair en onderhoudbaar | #154, #159, #160, #161, #163, #206 | PR #195: `SafeText`, `SourceLink`, `AiLabel`, `AiText` | 🟠 |
| FAD 3 | Integratie met backend via API's, state management | #206, #159, #160, #163 | PR #197 gesloten zonder merge; nog geen gemergede datalaag | 🔴 |
| FAD 4 | WCAG én XSS-preventie implementeren en valideren | #172, #174 | PR #195 (veilige tekst, veilige links, tests), eerste axe-check in AI-log | 🟠 |
| FAD 5 | Handmatige en geautomatiseerde tests, op meerdere devices en browsers | #170, #171, #174, #31 | Testplan (15-10-2026), 34 Vitest-tests in PR #195 | 🟠 |
| FAD 6 | Bundlers, dev-tools en AI-tools doelgericht inzetten | #188, #208, #216 | AI-workflow (`docs/ai-workflow/`), REVIEW.md Copilot-review (#194), AI-log | 🟠 |

Annieke (2-11-2026): beoordelingsscherm + Word-export is qua omvang genoeg voor FAD.

---

## 4. Bewijsstukken (genummerd)

De Afstudeernota vraagt genummerde bewijsstukken met een korte toelichting. Beroepsproducten krijgen feedback van de opdrachtgever.

| Nr | Bewijsstuk | Datum | Leeruitkomst / indicator | Feedback opdrachtgever | Waar |
|---|---|---|---|---|---|
| B01 | Plan van Aanpak | 15-10-2026 | (PJM, SP8) | Akkoord Theo 15-10-2026 (#4) | lokaal, nog toevoegen |
| B02 | Architectuur- en ontwerpeisen v1.7 | okt 2026 | FAD 1, FAD 4 | Validatie §6.2 (#153) | lokaal, nog toevoegen |
| B03 | Interviews HR-medewerkers en recruiters | okt 2026 | AD 1, AD 4, AIC 1, FAD 1 | – | verwerkt in AOE §2.2; verslagen nog toevoegen |
| B04 | Deskresearch – Slimme sourcing NVWA | 15-10-2026 | AD 1 | – | lokaal, nog toevoegen (#3) |
| B05 | Verslag scraping-demo | 29-09-2026 | AIC 2, AD 3 | – | projectmap |
| B06 | Testplan | 15-10-2026 | FAD 5 | – | lokaal, nog toevoegen (#31) |
| B07 | AI-workflow iteratie 2 | 27-10-2026 | FAD 6, AIC 6 | – | [`docs/ai-workflow/`](../ai-workflow/README.md) |
| B08 | AI-gebruikslog Joran | doorlopend | FAD 6, AIC 6 | – | [`docs/ai-log/joran.md`](../ai-log/joran.md) |
| B09 | PR #195 Basis beoordelen | 27-10-2026 | FAD 2, FAD 4, FAD 5 | – | PR #195 |

Aanvullen per nieuw product. Losse bewijsstukken (gespreksverslag, foto van een whiteboard, mail met feedback) ook nummeren.

## 5. Verantwoordingsportfolio (Afstudeernota §5)

| Onderdeel | Eis | Status |
|---|---|---|
| 1. Projectsamenvatting | ± 500 woorden, leesbaar zonder voorkennis | 🔴 |
| 2. Verantwoording | 2500–3000 woorden; belangrijkste acties per leeruitkomst, met verwijzing naar bewijsstukken, onderbouwing vanuit theorie en korte reflectie | 🔴 |
| 3. Bewijsstukken | Genummerd, met korte toelichting (zie §4) | 🟠 |
| 4. Praktijkfeedback | Ingevulde praktijkfeedbackformulieren + tussentijdse feedback | 🔴 |

**Voorwaarden (anders geen beoordeling):** professioneel taalgebruik, APA-bronvermelding, plagiaatcontrole in orde, verklaring dat je AI-niveau 2 hebt gevolgd (OER).

**Reviewrondes:** week 5 (Plan van Aanpak) · **week 10 (nu, #217)** · week 15. Daarna het assessmentgesprek met twee assessoren.

## 6. Reflectie per product

Annieke (2-11-2026): praktijkwerk telt pas als er een reflectie op staat. Per product kort (bijv. STARR of Korthagen):

- Wat was de situatie en wat deed je?
- Welke keuze maakte je en waarom (theorie, stakeholder, data)?
- Welke AI gebruikte je, wat nam je over, wat niet? Bij afgewezen AI-werk: vraag de AI waar de aanpak vandaan kwam en leg dat vast.
- Wat ging goed, wat zou je anders doen?

---

<sub>Bronnen: Beoordelingsformulieren ITVT-7.1AIP-26-BIT, ITVT-8.10AD-26 en ITVT-8.4FAD-26 · Beroepsproducten en BOKS per leeruitkomst (Canvas) · Afstudeernota ICT semester 7 2026-2027 · Profielbegeleiding BIT sessie 1 · Feedback Annieke Kuper 2-11-2026. Laatst bijgewerkt: 2-11-2026.</sub>
