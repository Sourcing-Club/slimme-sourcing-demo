# Uitrol naar Azure

De app draait in Azure Container Apps, in het Azure-abonnement van de NVWA. We gebruiken de
[Azure Developer CLI](https://learn.microsoft.com/azure/developer/azure-developer-cli/pipeline-github-actions) (`azd`,
[azure.yaml](../azure.yaml)). Elke push op de branch **`ACC`** (acceptatie) rolt GitHub Actions uit naar de acceptatieomgeving in Azure
([azure-dev.yml](../.github/workflows/azure-dev.yml)). Keuze van 15-12-2026: GitHub Actions, geen Azure DevOps, omdat de
checks en de verplichte reviews daar al staan (#155).

## Wat er in Azure staat

Alles staat in één resourcegroep in **West Europe** (Nederland). Het sjabloon is [infra/main.bicep](../infra/main.bicep).

| Onderdeel | Azure-dienst | Bereikbaar |
|---|---|---|
| Frontend | Container App | Publiek, alleen https |
| Backend | Container App (precies 1 replica) | Alleen binnen de omgeving |
| SearXNG | Container App (image met `searxng/settings.yml`) | Alleen binnen de omgeving. Nooit publiek: de limiter staat uit |
| Database | Azure Database for PostgreSQL Flexible Server (B1ms) | Alleen via het privénetwerk, geen publiek adres |
| Images | Azure Container Registry (Basic), of een bestaande via `AZURE_EXISTING_REGISTRY` | Apps halen images op met een eigen identiteit, zonder wachtwoord |
| Logs | Log Analytics (30 dagen) | Onze logs bevatten geen persoonsgegevens |

Nog niet in Azure: het taalmodel (Open WebUI, `AI_ENABLED=false`), Kev (matching) en Prometheus + Grafana (#173).
**Zonder taalmodel kan niemand een zoekopdracht starten** (`503`). Daarvoor moeten `OPENWEBUI_URL`, `OPENWEBUI_API_KEY`
(als secret) en `OPENWEBUI_MODEL` nog naar de backend-app; daarna kan `aiEnabled` aan. Zonder `KEV_URL` werkt zoeken
wel, maar krijgen kandidaten geen beoordeling.

## Eenmalig instellen

Doe dit op je eigen computer, in de map van de repo, op de branch `ACC` (`azd pipeline config` maakt de OIDC-koppeling voor de branch waar je op staat). Nodig:
[azd](https://learn.microsoft.com/azure/developer/azure-developer-cli/install-azd) en Docker.

```bash
azd auth login
azd env new acc                                         # naam van de azd-omgeving: acceptatie
azd env set AZURE_LOCATION westeurope
azd env set AZURE_SUBSCRIPTION_ID <id-van-het-NVWA-abonnement>
azd env set AZURE_RESOURCE_GROUP rg-sourcing-demo
azd env set POSTGRES_PASSWORD "$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
# Optioneel: een Container Registry die al in rg-sourcing-demo staat (anders maakt het sjabloon er een):
# azd env set AZURE_EXISTING_REGISTRY <naam-registry>
# Optioneel, als je een bestaande omgeving of frontend-app wilt gebruiken:
# azd env set AZURE_CONTAINER_APPS_ENVIRONMENT <naam>
# azd env set AZURE_FRONTEND_APP <naam>

azd pipeline config                                     # kies GitHub
```

`azd pipeline config` doet in één keer:

- een app-registratie (service principal) maken voor GitHub, met een *federated credential* (OIDC) voor deze branch;
- die rollen geven op het abonnement (standaard Contributor en User Access Administrator);
- in GitHub de variabelen `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AZURE_ENV_NAME`,
  `AZURE_LOCATION`, `AZURE_RESOURCE_GROUP` (en `AZURE_EXISTING_REGISTRY` als je die zette) zetten, en het secret `POSTGRES_PASSWORD`. Het geheim van SearXNG maakt het sjabloon zelf.

**Sandbox: alles blijft in `rg-sourcing-demo`.** Het sjabloon (`targetScope = 'resourceGroup'`) maakt niets buiten die
resourcegroep, en `azd provision` heeft met `AZURE_RESOURCE_GROUP` alleen rechten op de resourcegroep nodig
([bron](https://learn.microsoft.com/azure/developer/azure-developer-cli/resource-group-scoped-deployments)). Alleen
`azd pipeline config` wil standaard rollen op het hele abonnement geven. In een sandbox lukt dat meestal niet: volg dan
*Zonder azd pipeline config* hieronder.

**Rechten.** Daarvoor moet je in Entra ID een app-registratie mogen maken en op het abonnement rollen mogen geven. Bij de
NVWA mag dat vaak alleen IT. Dan maakt IT de app-registratie (liefst met rollen op alleen `rg-sourcing-demo`) en geef je
die mee: `azd pipeline config --principal-id <id>`. Zelf de stappen doen kan ook: zie *Zonder azd pipeline config*.

Zolang `AZURE_CLIENT_ID` leeg is, slaat de workflow alles over. Er gaat dus niets mis voordat Azure klaar is.

### Zonder azd pipeline config

1. App-registratie met federated credential: issuer `https://token.actions.githubusercontent.com`, subject
   `repo:Sourcing-Club/slimme-sourcing-demo:ref:refs/heads/ACC`, audience `api://AzureADTokenExchange`.
2. Rollen op `rg-sourcing-demo`: **Contributor** en **Role Based Access Control Administrator** (die laatste geeft de apps
   het recht `AcrPull` op de registry).
3. Resource providers: `Microsoft.App`, `Microsoft.ContainerRegistry`, `Microsoft.DBforPostgreSQL`, `Microsoft.Network`,
   `Microsoft.OperationalInsights`.
4. In GitHub (Settings → Secrets and variables → Actions) de variabelen en secrets van hierboven met de hand zetten.

### Zonder app-registratie: managed identity in de resourcegroep

Mag je geen app-registratie of service principal maken (bijv. *configure service principal* faalt), gebruik dan een
**user-assigned managed identity**. Die maak je in de resourcegroep zelf, dus zonder rechten in Entra ID. De workflow
werkt er zonder aanpassing mee: `azd auth login --federated-credential-provider github` gebruikt de client-id van de
identity.

1. Portal → *Managed Identities* → *Create*: resourcegroep `rg-sourcing-demo`, regio West Europe, naam bijv.
   `id-github-acc`.
2. In die identity: *Federated credentials* → *Add* → scenario *GitHub Actions deploying Azure resources*.
   Organisatie `Sourcing-Club`, repository `slimme-sourcing-demo`, entity *Branch*, branch `ACC`.
3. `rg-sourcing-demo` → *Access control (IAM)* → *Add role assignment*: geef de identity **Contributor** en
   **Role Based Access Control Administrator**. Dit lukt alleen als jij zelf Owner of User Access Administrator op de
   resourcegroep bent; anders vraag je het aan wie dat wel is.
4. In GitHub: `AZURE_CLIENT_ID` = de *Client ID* van de identity (tabblad *Overview*), `AZURE_TENANT_ID` en
   `AZURE_SUBSCRIPTION_ID` zoals hierboven, plus de overige variabelen en het secret `POSTGRES_PASSWORD`.

### Snelste start: met de hand vanuit de Cloud Shell

Zonder GitHub-koppeling, alles in `rg-sourcing-demo`. Open de Cloud Shell (Bash) in de portal; `azd` staat er al op.

```bash
git clone -b ACC https://github.com/Sourcing-Club/slimme-sourcing-demo.git
cd slimme-sourcing-demo
azd config set auth.useAzCliAuth true          # inloggen met je Cloud Shell-account
azd env new acc
azd env set AZURE_SUBSCRIPTION_ID "$(az account show --query id -o tsv)"
azd env set AZURE_LOCATION westeurope
azd env set AZURE_RESOURCE_GROUP rg-sourcing-demo
azd env set AZURE_EXISTING_REGISTRY <naam-registry>   # weglaten = het sjabloon maakt er een
azd env set POSTGRES_PASSWORD "$(openssl rand -base64 32 | tr -dc 'A-Za-z0-9')"
azd up
```

De images worden in de registry gebouwd (`remoteBuild` in `azure.yaml`), dus Docker is niet nodig. Je eigen account
heeft dan wel Contributor en Role Based Access Control Administrator (of Owner) op `rg-sourcing-demo` nodig.

## Wat de workflow doet

1. Inloggen bij Azure met OIDC (een kortlevend token per run, geen wachtwoord in GitHub).
2. `azd provision`: registry, netwerk, database, logs en de apps bijwerken ([infra/main.bicep](../infra/main.bicep)).
3. `azd deploy`: de images van frontend, backend en SearXNG bouwen, in de registry zetten en in de apps zetten.
4. Alleen de eerste keer: nog één keer `azd provision`. Bij de eerste provision draaide er een voorbeeld-image; nu gaan de
   echte poorten en de controles (`/health`, `/login`) aan.
5. Rooktest: de loginpagina moet binnen 3 minuten antwoorden. Het adres staat in de samenvatting van de run.

Nieuwe versie naar ACC: merge eerst in `prototype/iteration-2` (met review en groene checks), zet die versie daarna op `ACC`. Handmatig opnieuw uitrollen: Actions → *Uitrol Azure* → *Run workflow*. Vanaf je eigen computer kan ook: `azd up`.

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

## App Service (Web Apps, Publish = Code)

Op ACC draait de app nu ook als twee Web Apps, elk met een workflow van het Deployment Center:

| Web App | Workflow | Runtime |
|---|---|---|
| `sourcing-demo-frontend` | [acc_sourcing-demo-frontend.yml](../.github/workflows/acc_sourcing-demo-frontend.yml) | Node 24 LTS |
| `sourcing-demo-backend` | [acc_sourcing-demo-backend.yml](../.github/workflows/acc_sourcing-demo-backend.yml) | Python 3.13 |

De database is de PostgreSQL-server `sourcing-demo-backend-server` met database `sourcing-demo-backend-database`
(gemaakt met *Web App + Database*). Gebruikersnaam en wachtwoord staan in de app-instelling
`AZURE_POSTGRESQL_CONNECTIONSTRING` die de wizard maakte.

**Omgevingsvariabelen frontend** (Settings → Environment variables)

| Naam | Waarde |
|---|---|
| `BACKEND_URL` | `https://<adres-van-sourcing-demo-backend>` (zie Overview → Default domain) |
| `SCM_DO_BUILD_DURING_DEPLOYMENT` | `false` (de workflow levert een gebouwd pakket) |
| `NEXT_TELEMETRY_DISABLED` | `1` |

Startup command leeg laten: `npm start` start `server.js`.

**Omgevingsvariabelen backend**

| Naam | Waarde |
|---|---|
| `ALLOWED_ORIGINS` | `https://<adres-van-sourcing-demo-frontend>` |
| `LOG_LEVEL` | `INFO` |
| `AI_ENABLED` | `true`, samen met de `OPENWEBUI_*`-waarden. Bij `false` kan niemand een zoekopdracht starten (`503`) |
| `OPENWEBUI_URL`, `OPENWEBUI_API_KEY`, `OPENWEBUI_MODEL` | onze eigen Open WebUI; zet de sleutel als Key Vault-referentie of verborgen instelling |
| `KEV_URL`, `KEV_API_KEY`, `KEV_MODEL` | adres, sleutel en model van Kev; zonder `KEV_URL` geen beoordeling |
| `ENABLED_SOURCES` | `orcid` (open register, geen sleutel of SearXNG nodig) |
| `XRAY_PROVIDERS`, `SEARXNG_URL` | pas als SearXNG draait: `searxng` en het adres; zet dan ook `linkedin-xray` in `ENABLED_SOURCES` |

De database hoef je niet in te stellen: de backend gebruikt `AZURE_POSTGRESQL_CONNECTIONSTRING` die de wizard al zette
(`backend/appservice/gunicorn.conf.py`). Wil je een andere database, zet dan `DATABASE_URL` of de `POSTGRES_*`-waarden.

**Geen startup command nodig** (laat het veld leeg). De workflow zet `application.py` en `gunicorn.conf.py` in de root;
App Service start dan zelf `gunicorn application:app`, en gunicorn werkt eerst de database bij (alembic) en start één
uvicorn-worker. De pakketten zitten in het pakket (`vendor`), dus `SCM_DO_BUILD_DURING_DEPLOYMENT` maakt niet uit.

Eerste gebruiker: open *Development Tools → SSH* bij de backend en voer uit:
`cd /home/site/wwwroot && python manage.py create-user naam@voorbeeld.nl --role admin` (vraagt om het wachtwoord).

Eén ding wel in de portal: runtime **Python 3.13** (Settings → Configuration → General settings), dezelfde versie als
waarmee de workflow de pakketten bouwt.

**Let op:** SearXNG is een container en past niet in een Web App met *Code*: gebruik daarvoor een Web App for Containers
of een Container App met `searxng/Dockerfile`. Een Web App is standaard publiek: zet bij de backend en SearXNG
*Networking → Access restrictions* aan, zodat alleen de frontend erbij kan.
