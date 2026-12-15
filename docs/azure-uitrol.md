# Uitrol naar Azure

De app draait in Azure Container Apps, in het Azure-abonnement van de NVWA. Na elke merge op `prototype/iteration-2` rolt
GitHub Actions de nieuwe versie uit ([deploy-azure.yml](../.github/workflows/deploy-azure.yml)). Keuze van 15-12-2026: we
houden GitHub Actions (geen Azure DevOps), omdat de checks en de verplichte reviews daar al staan (#155).

## Wat er in Azure staat

Alles staat in één resourcegroep in **West Europe** (Nederland). Het sjabloon is [infra/main.bicep](../infra/main.bicep).

| Onderdeel | Azure-dienst | Bereikbaar |
|---|---|---|
| Frontend | Container App | Publiek, alleen https |
| Backend | Container App (precies 1 replica) | Alleen binnen de omgeving |
| SearXNG | Container App (image met `searxng/settings.yml`) | Alleen binnen de omgeving. Nooit publiek: de limiter staat uit |
| Database | Azure Database for PostgreSQL Flexible Server (B1ms) | Alleen via het privénetwerk, geen publiek adres |
| Images | Azure Container Registry (Basic) | Apps halen images op met een eigen identiteit, zonder wachtwoord |
| Logs | Log Analytics (30 dagen) | Onze logs bevatten geen persoonsgegevens |

Nog niet in Azure: het taalmodel (Ollama, `AI_ENABLED=false`) en Prometheus + Grafana (#173). Ollama kan later als interne
Container App erbij, met een T4-GPU (kan in West Europe, vraagt quotum) of op CPU (traag). Het model moet dan op Azure
Files staan, anders is het weg na een herstart.

## Eenmalig instellen

**In Azure** (vaak via NVWA-IT, want een app-registratie maak je in Entra ID):

1. De resourcegroep `rg-sourcing-demo` in West Europe (bestaat al).
2. Een app-registratie voor GitHub, met een *federated credential*:
   - Issuer: `https://token.actions.githubusercontent.com`
   - Subject: `repo:Sourcing-Club/slimme-sourcing-demo:environment:azure`
   - Audience: `api://AzureADTokenExchange`
3. Voor die app-registratie, op de resourcegroep: **Contributor** en **Role Based Access Control Administrator**
   (die laatste geeft de apps het recht `AcrPull` op de registry).
4. Geregistreerde resource providers: `Microsoft.App`, `Microsoft.ContainerRegistry`, `Microsoft.DBforPostgreSQL`,
   `Microsoft.Network`, `Microsoft.OperationalInsights`.

**In GitHub** (Settings → Environments → nieuwe omgeving `azure`). Zet er een verplichte goedkeuring op als een mens elke
uitrol moet goedkeuren.

| Soort | Naam | Waarde |
|---|---|---|
| Variabele | `AZURE_CLIENT_ID` | Client-id van de app-registratie |
| Variabele | `AZURE_TENANT_ID` | Tenant-id van de NVWA |
| Variabele | `AZURE_SUBSCRIPTION_ID` | Id van het abonnement |
| Variabele | `AZURE_RESOURCE_GROUP` | `rg-sourcing-demo` |
| Variabele (optioneel) | `AZURE_ENVIRONMENT_NAME`, `AZURE_FRONTEND_APP` | Namen als die al bestaan; anders kiest het sjabloon ze |
| Secret | `POSTGRES_PASSWORD` | Lang en willekeurig, nergens anders gebruikt |
| Secret | `SEARXNG_SECRET` | Lang en willekeurig: `python3 -c "import secrets; print(secrets.token_urlsafe(48))"` |

Zolang `AZURE_CLIENT_ID` leeg is, slaat de workflow alles over. Er gaat dus niets mis voordat Azure klaar is.

## Wat de workflow doet

1. Inloggen bij Azure met OIDC (een kortlevend token per run, geen wachtwoord in GitHub).
2. De basis bijwerken: registry, netwerk, database, logs (`deployApps=false`).
3. De images van frontend, backend en SearXNG bouwen en in de registry zetten, met de commit-hash als tag.
4. De apps naar die tag zetten (`deployApps=true`). De backend werkt bij het starten de database bij (alembic).
5. Rooktest: de loginpagina moet binnen 3 minuten antwoorden. Het adres staat daarna bij de run in GitHub.

Handmatig opnieuw uitrollen: Actions → *Uitrol Azure* → *Run workflow*.

## Eerste gebruiker aanmaken

Testaccounts (`seed-test-users`) horen niet in Azure. Maak een echte gebruiker aan in de backend-container:

```bash
az containerapp exec --resource-group rg-sourcing-demo --name ca-sourcing-backend \
  --command "python -m app.cli create-user naam@voorbeeld.nl --role admin"
```

Het wachtwoord wordt gevraagd en komt niet in de shell-geschiedenis.

## Let op

- **Data blijft in de EU** (West Europe), maar Microsoft is een Amerikaans bedrijf (CLOUD Act). Neem die afweging op in
  het adviesrapport en in AOE §4.3.
- **Kosten:** de database, de registry en drie apps die altijd aan staan kosten samen elke maand geld, ook als niemand de
  app gebruikt. Reken het na met de Azure-prijscalculator en zet de app uit als hij niet nodig is.
- **Niets publiek behalve de frontend.** Zet nooit `external: true` op de backend of op SearXNG.
