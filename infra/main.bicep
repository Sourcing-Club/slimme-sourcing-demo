// Slimme Sourcing in Azure: dezelfde onderdelen als docker-compose.yml, maar dan in Azure Container Apps.
// Dit sjabloon hoort bij de Azure Developer CLI (azd, zie azure.yaml): `azd provision` maakt de resources,
// `azd deploy` bouwt de images en zet ze in de apps. Uitleg en eenmalige stappen: docs/azure-uitrol.md.
//
// Wat naar buiten open staat: alleen de frontend (https). Backend, SearXNG en de database zijn alleen intern
// bereikbaar. SearXNG nooit openzetten: de limiter staat uit (searxng/settings.yml).

targetScope = 'resourceGroup'

@description('Korte naam, wordt deel van alle resourcenamen.')
@minLength(3)
@maxLength(12)
param appName string = 'sourcing'

@description('Regio. West Europe = Nederland. Data blijft zo in de EU.')
param location string = resourceGroup().location

@description('Naam van de azd-omgeving (AZURE_ENV_NAME). Komt als tag op alle resources.')
param environmentName string

// azd zet deze op true als de app al bestaat. Dan houden we het image dat er nu in draait; anders een tijdelijk
// voorbeeld-image tot de eerste `azd deploy`.
param frontendExists bool = false
param backendExists bool = false
param searxngExists bool = false

@description('Wachtwoord van de databasebeheerder. Komt uit een GitHub-secret, nooit uit de repo.')
@secure()
param postgresPassword string


param postgresUser string = 'sourcing'
param postgresDb string = 'sourcing'

@description('Naam van de Container Apps-omgeving. Leeg = cae-<appName>.')
param containerAppsEnvironmentName string = ''

@description('Naam van de Container App voor de frontend (het publieke adres). Leeg = ca-<appName>-frontend.')
param frontendAppName string = ''

@description('Zie .env.example. Staat uit tot er een taalmodel in Azure draait (zie docs/azure-uitrol.md).')
param aiEnabled bool = false

var suffix = uniqueString(resourceGroup().id)
// Geheim van SearXNG: afgeleid van het databasewachtwoord, dus vast per omgeving en niet te raden zonder dat wachtwoord.
// Zo is er geen apart secret nodig. SearXNG is alleen intern bereikbaar.
var searxngSecret = '${uniqueString(postgresPassword, 'searxng-1')}${uniqueString(postgresPassword, 'searxng-2')}'
var tags = { 'azd-env-name': environmentName }
// Tijdelijk image voor de allereerste keer, tot `azd deploy` het echte image zet.
// Dat image luistert op poort 80; daarom staat targetPort de eerste keer ook op 80.
var placeholderImage = 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'
var names = {
  logs: 'log-${appName}'
  identity: 'id-${appName}'
  registry: toLower('acr${appName}${suffix}')
  vnet: 'vnet-${appName}'
  postgres: 'psql-${appName}-${suffix}'
  environment: empty(containerAppsEnvironmentName) ? 'cae-${appName}' : containerAppsEnvironmentName
  frontend: empty(frontendAppName) ? 'ca-${appName}-frontend' : frontendAppName
  backend: 'ca-${appName}-backend'
  searxng: 'ca-${appName}-searxng'
}

// ---------- Logs (Container Apps stuurt stdout van de apps hierheen; onze logs bevatten geen persoonsgegevens) ----------

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: names.logs
  location: location
  tags: tags
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}

// ---------- Registry voor de images, apps halen ze op met een eigen identiteit (geen wachtwoord) ----------

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: names.identity
  location: location
  tags: tags
}

@description('Naam van een Container Registry die al in deze resourcegroep staat. Leeg = het sjabloon maakt er een.')
param existingRegistryName string = ''

var useExistingRegistry = !empty(existingRegistryName)

resource registryNew 'Microsoft.ContainerRegistry/registries@2023-07-01' = if (!useExistingRegistry) {
  name: names.registry
  location: location
  tags: tags
  sku: { name: 'Basic' }
  properties: {
    adminUserEnabled: false
  }
}

resource registryExisting 'Microsoft.ContainerRegistry/registries@2023-07-01' existing = if (useExistingRegistry) {
  name: existingRegistryName
}

var registryName = useExistingRegistry ? existingRegistryName : names.registry
var registryLoginServer = useExistingRegistry
  ? registryExisting!.properties.loginServer
  : registryNew!.properties.loginServer

// Rol 'AcrPull' (vaste id van Azure): de apps mogen images uit de registry halen.
var acrPullRoleId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7f951dda-4ed3-4680-a7ca-43fe172d538d')

resource acrPullNew 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!useExistingRegistry) {
  name: guid(resourceGroup().id, names.registry, identity.id, acrPullRoleId)
  scope: registryNew
  properties: {
    roleDefinitionId: acrPullRoleId
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

resource acrPullExisting 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (useExistingRegistry) {
  name: guid(resourceGroup().id, existingRegistryName, identity.id, acrPullRoleId)
  scope: registryExisting
  properties: {
    roleDefinitionId: acrPullRoleId
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

// ---------- Netwerk: apps en database in één privé netwerk ----------

resource vnet 'Microsoft.Network/virtualNetworks@2024-05-01' = {
  name: names.vnet
  location: location
  tags: tags
  properties: {
    addressSpace: { addressPrefixes: ['10.20.0.0/16'] }
    subnets: [
      {
        name: 'apps'
        properties: {
          addressPrefix: '10.20.0.0/23'
          delegations: [{ name: 'apps', properties: { serviceName: 'Microsoft.App/environments' } }]
        }
      }
      {
        name: 'database'
        properties: {
          addressPrefix: '10.20.2.0/24'
          delegations: [{ name: 'database', properties: { serviceName: 'Microsoft.DBforPostgreSQL/flexibleServers' } }]
        }
      }
    ]
  }
}

resource postgresDns 'Microsoft.Network/privateDnsZones@2020-06-01' = {
  name: '${names.postgres}.private.postgres.database.azure.com'
  location: 'global'
  tags: tags
}

resource postgresDnsLink 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2020-06-01' = {
  parent: postgresDns
  name: 'vnet-link'
  location: 'global'
  tags: tags
  properties: {
    registrationEnabled: false
    virtualNetwork: { id: vnet.id }
  }
}

// ---------- Database: beheerde PostgreSQL, zonder publiek adres ----------

resource postgres 'Microsoft.DBforPostgreSQL/flexibleServers@2024-08-01' = {
  name: names.postgres
  location: location
  tags: tags
  sku: {
    name: 'Standard_B1ms'
    tier: 'Burstable'
  }
  properties: {
    version: '17'
    administratorLogin: postgresUser
    administratorLoginPassword: postgresPassword
    storage: { storageSizeGB: 32 }
    backup: {
      backupRetentionDays: 7
      geoRedundantBackup: 'Disabled'
    }
    highAvailability: { mode: 'Disabled' }
    network: {
      delegatedSubnetResourceId: '${vnet.id}/subnets/database'
      privateDnsZoneArmResourceId: postgresDns.id
      publicNetworkAccess: 'Disabled'
    }
  }
  dependsOn: [postgresDnsLink]
}

resource postgresDatabase 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2024-08-01' = {
  parent: postgres
  name: postgresDb
  properties: {
    charset: 'UTF8'
    collation: 'en_US.utf8'
  }
}

// ---------- Container Apps-omgeving ----------

resource environment 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: names.environment
  location: location
  tags: tags
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logs.properties.customerId
        sharedKey: logs.listKeys().primarySharedKey
      }
    }
    vnetConfiguration: {
      infrastructureSubnetId: '${vnet.id}/subnets/apps'
      internal: false
    }
    workloadProfiles: [{ name: 'Consumption', workloadProfileType: 'Consumption' }]
  }
}

var frontendUrl = 'https://${names.frontend}.${environment.properties.defaultDomain}'
var registryConfig = [{ server: registryLoginServer, identity: identity.id }]
var identityConfig = {
  type: 'UserAssigned'
  userAssignedIdentities: { '${identity.id}': {} }
}

// SearXNG: alleen intern bereikbaar (ingress external=false).
resource searxngExisting 'Microsoft.App/containerApps@2024-03-01' existing = if (searxngExists) {
  name: names.searxng
}

resource searxng 'Microsoft.App/containerApps@2024-03-01' = {
  name: names.searxng
  location: location
  tags: union(tags, { 'azd-service-name': 'searxng' })
  identity: identityConfig
  properties: {
    environmentId: environment.id
    workloadProfileName: 'Consumption'
    configuration: {
      ingress: { external: false, targetPort: searxngExists ? 8080 : 80, transport: 'http' }
      registries: registryConfig
      secrets: [{ name: 'searxng-secret', value: searxngSecret }]
    }
    template: {
      containers: [
        {
          name: 'searxng'
          image: searxngExists ? searxngExisting!.properties.template.containers[0].image : placeholderImage
          resources: { cpu: json('0.5'), memory: '1Gi' }
          env: [
            { name: 'SEARXNG_SECRET', secretRef: 'searxng-secret' }
            { name: 'SEARXNG_BASE_URL', value: 'http://${names.searxng}/' }
          ]
        }
      ]
      scale: { minReplicas: 1, maxReplicas: 1 }
    }
  }
  dependsOn: [acrPullNew, acrPullExisting]
}

// Backend: alleen intern. Precies één replica: één proces = één gedeelde limiet per externe dienst (backend/Dockerfile).
resource backendExisting 'Microsoft.App/containerApps@2024-03-01' existing = if (backendExists) {
  name: names.backend
}

resource backend 'Microsoft.App/containerApps@2024-03-01' = {
  name: names.backend
  location: location
  tags: union(tags, { 'azd-service-name': 'backend' })
  identity: identityConfig
  properties: {
    environmentId: environment.id
    workloadProfileName: 'Consumption'
    configuration: {
      ingress: { external: false, targetPort: backendExists ? 8000 : 80, transport: 'http' }
      registries: registryConfig
      secrets: [{ name: 'postgres-password', value: postgresPassword }]
    }
    template: {
      containers: [
        {
          name: 'backend'
          image: backendExists ? backendExisting!.properties.template.containers[0].image : placeholderImage
          resources: { cpu: json('0.5'), memory: '1Gi' }
          env: [
            { name: 'POSTGRES_HOST', value: postgres.properties.fullyQualifiedDomainName }
            { name: 'POSTGRES_PORT', value: '5432' }
            { name: 'POSTGRES_USER', value: postgresUser }
            { name: 'POSTGRES_PASSWORD', secretRef: 'postgres-password' }
            { name: 'POSTGRES_DB', value: postgresDb }
            { name: 'LOG_LEVEL', value: 'INFO' }
            { name: 'ENABLED_SOURCES', value: 'linkedin-xray' }
            { name: 'XRAY_PROVIDERS', value: 'searxng' }
            { name: 'SEARXNG_URL', value: 'http://${names.searxng}' }
            { name: 'ALLOWED_ORIGINS', value: frontendUrl }
            { name: 'SESSION_MAX_HOURS', value: '8' }
            { name: 'AI_ENABLED', value: string(aiEnabled) }
          ]
          // Het voorbeeld-image luistert niet op /health: de controle pas aanzetten als het echte image draait.
          probes: backendExists ? [
            {
              type: 'Liveness'
              httpGet: { path: '/health', port: 8000 }
              initialDelaySeconds: 20
              periodSeconds: 15
            }
          ] : []
        }
      ]
      scale: { minReplicas: 1, maxReplicas: 1 }
    }
  }
  dependsOn: [acrPullNew, acrPullExisting, postgresDatabase]
}

// Frontend: het enige dat publiek is (https, het certificaat regelt Azure).
resource frontendExisting 'Microsoft.App/containerApps@2024-03-01' existing = if (frontendExists) {
  name: names.frontend
}

resource frontend 'Microsoft.App/containerApps@2024-03-01' = {
  name: names.frontend
  location: location
  tags: union(tags, { 'azd-service-name': 'frontend' })
  identity: identityConfig
  properties: {
    environmentId: environment.id
    workloadProfileName: 'Consumption'
    configuration: {
      ingress: { external: true, targetPort: frontendExists ? 3000 : 80, transport: 'http', allowInsecure: false }
      registries: registryConfig
    }
    template: {
      containers: [
        {
          name: 'frontend'
          image: frontendExists ? frontendExisting!.properties.template.containers[0].image : placeholderImage
          resources: { cpu: json('0.5'), memory: '1Gi' }
          env: [{ name: 'BACKEND_URL', value: 'http://${names.backend}' }]
          probes: frontendExists ? [
            {
              type: 'Liveness'
              httpGet: { path: '/login', port: 3000 }
              initialDelaySeconds: 20
              periodSeconds: 15
            }
          ] : []
        }
      ]
      scale: { minReplicas: 1, maxReplicas: 2 }
    }
  }
  dependsOn: [acrPullNew, acrPullExisting]
}

// azd leest deze uitvoer: naar deze registry pusht `azd deploy` de images.
output AZURE_CONTAINER_REGISTRY_ENDPOINT string = registryLoginServer
output AZURE_CONTAINER_REGISTRY_NAME string = registryName
output SERVICE_FRONTEND_URL string = frontendUrl
// true bij de allereerste uitrol: de workflow draait dan na `azd deploy` nog één keer `azd provision`, zodat de
// poorten en de controles van de echte images aan gaan.
output APPS_WERE_NEW bool = !frontendExists || !backendExists || !searxngExists
