# Featurekaart: Monitoring en health

| | |
|---|---|
| **Issue** | #173 |
| **Eigenaar** | Issam |
| **Leeruitkomsten** | `BSD 6` `DEV 5` |
| **Hangt af van** | backend-skelet, Docker Compose, testset matchkwaliteit (#168) |
| **Ontwerp** | AOE §4.3 (v1.7) |

## Wat moet het doen
Zien of de app draait, hoe snel hij is, en of de kwaliteit van het model niet achteruitgaat (modeldrift).

## Acceptatiecriteria
- [ ] `/health` met status van app, database, het taalmodel (Open WebUI) en bronnen
- [ ] Prometheus-metrics: verzoeken, fouten, duur zoekopdracht, duur AI-aanroep
- [ ] Grafana-dashboard in de repo (als bestand), start mee met Docker Compose
- [ ] Matchscore op de testset als metric → zichtbaar in Grafana (modeldrift)
- [ ] Gestructureerde logging (JSON) met `correlationId`, **zonder persoonsgegevens** (test dit)
- [ ] Alert of duidelijke drempel bij fouten en bij dalende matchscore

## Let op
- Het meten van modeldrift is het sterkste bewijs voor DEV 5. Bewaar screenshots van het dashboard.

## Input voor de AI
- `AGENTS.md`, `01-projectcontext.md`, deze kaart, `docker-compose.yml`

## Bewijs
- Dashboard + health-tests (BSD 6), MLOps/modeldrift (DEV 5), log
