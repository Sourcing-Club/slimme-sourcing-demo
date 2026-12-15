// Slimme Sourcing in Azure: dezelfde onderdelen als docker-compose.yml, maar dan in Azure Container Apps.
// Uitleg en eenmalige stappen: docs/azure-uitrol.md. De uitrol-workflow (.github/workflows/deploy-azure.yml) draait dit
// bestand twee keer: eerst met deployApps=false (registry, netwerk, database), dan met de nieuwe images.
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

@description('false = alleen de basis (registry, netwerk, database, logs). true = ook de apps.')
param deployApps bool = true

@description('Tag van de images in de registry, bijv. de commit-hash.')
param imageTag string = 'latest'

@description('Wachtwoord van de databasebeheerder. Komt uit een GitHub-secret, nooit uit de repo.')
@secure()
param postgresPassword string

@description('Geheim van SearXNG. Komt uit een GitHub-secret, nooit uit de repo.')
@secure()
param searxngSecret string

param postgresUser string = 'sourcing'
param postgresDb string = 'sourcing'

@description('Naam van de Container Apps-omgeving. Leeg = cae-<appName>.')
param environmentName string = ''

@description('Naam van de Container App voor de frontend (het publieke adres). Leeg = ca-<appName>-frontend.')
param frontendAppName string = ''

@description('Zie .env.example. Staat uit tot er een taalmodel in Azure draait (zie docs/azure-uitrol.md).')
param aiEnabled bool = false

var suffix = uniqueString(resourceGroup().id)
var names = {
  logs: 'log-${appName}'
  identity: 'id-${appName}'
  registry: toLower('acr${appName}${suffix}')
  vnet: 'vnet-${appName}'
  postgres: 'psql-${appName}-${suffix}'
  environment: empty(environmentName) ? 'cae-${appName}' : environmentName
  frontend: empty(frontendAppName) ? 'ca-${appName}-frontend' : frontendAppName
  backend: 'ca-${appName}-backend'
  searxng: 'ca-${appName}-searxng'
}

// ---------- Logs (Container Apps stuurt stdout van de apps hierheen; onze logs bevatten geen persoonsgegevens) ----------

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: names.logs
  location: location
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}

// ---------- Registry voor de images, apps halen ze op met een eigen identiteit (geen wachtwoord) ----------

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: names.identity
  location: location
}

resource registry 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: names.registry
  location: location
  sku: { name: 'Basic' }
  properties: {
    adminUserEnabled: false
  }
}

// Rol 'AcrPull' (vaste id van Azure).
var acrPullRoleId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7f951dda-4ed3-4680-a7ca-43fe172d538d')

resource acrPull 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(registry.id, identity.id, acrPullRoleId)
  scope: registry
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
}

resource postgresDnsLink 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2020-06-01' = {
  parent: postgresDns
  name: 'vnet-link'
  location: 'global'
  properties: {
    registrationEnabled: false
    virtualNetwork: { id: vnet.id }
  }
}

// ---------- Database: beheerde PostgreSQL, zonder publiek adres ----------

resource postgres 'Microsoft.DBforPostgreSQL/flexibleServers@2024-08-01' = {
  name: names.postgres
  location: location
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
var registryConfig = [{ server: registry.properties.loginServer, identity: identity.id }]
var identityConfig = {
  type: 'UserAssigned'
  userAssignedIdentities: { '${identity.id}': {} }
}

// SearXNG: alleen intern bereikbaar (ingress external=false).
resource searxng 'Microsoft.App/containerApps@2024-03-01' = if (deployApps) {
  name: names.searxng
  location: location
  identity: identityConfig
  properties: {
    environmentId: environment.id
    workloadProfileName: 'Consumption'
    configuration: {
      ingress: { external: false, targetPort: 8080, transport: 'http' }
      registries: registryConfig
      secrets: [{ name: 'searxng-secret', value: searxngSecret }]
    }
    template: {
      containers: [
        {
          name: 'searxng'
          image: '${registry.properties.loginServer}/searxng:${imageTag}'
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
  dependsOn: [acrPull]
}

// Backend: alleen intern. Precies één replica: één proces = één gedeelde limiet per externe dienst (backend/Dockerfile).
resource backend 'Microsoft.App/containerApps@2024-03-01' = if (deployApps) {
  name: names.backend
  location: location
  identity: identityConfig
  properties: {
    environmentId: environment.id
    workloadProfileName: 'Consumption'
    configuration: {
      ingress: { external: false, targetPort: 8000, transport: 'http' }
      registries: registryConfig
      secrets: [{ name: 'postgres-password', value: postgresPassword }]
    }
    template: {
      containers: [
        {
          name: 'backend'
          image: '${registry.properties.loginServer}/backend:${imageTag}'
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
          probes: [
            {
              type: 'Liveness'
              httpGet: { path: '/health', port: 8000 }
              initialDelaySeconds: 20
              periodSeconds: 15
            }
          ]
        }
      ]
      scale: { minReplicas: 1, maxReplicas: 1 }
    }
  }
  dependsOn: [acrPull, postgresDatabase]
}

// Frontend: het enige dat publiek is (https, het certificaat regelt Azure).
resource frontend 'Microsoft.App/containerApps@2024-03-01' = if (deployApps) {
  name: names.frontend
  location: location
  identity: identityConfig
  properties: {
    environmentId: environment.id
    workloadProfileName: 'Consumption'
    configuration: {
      ingress: { external: true, targetPort: 3000, transport: 'http', allowInsecure: false }
      registries: registryConfig
    }
    template: {
      containers: [
        {
          name: 'frontend'
          image: '${registry.properties.loginServer}/frontend:${imageTag}'
          resources: { cpu: json('0.5'), memory: '1Gi' }
          env: [{ name: 'BACKEND_URL', value: 'http://${names.backend}' }]
          probes: [
            {
              type: 'Liveness'
              httpGet: { path: '/login', port: 3000 }
              initialDelaySeconds: 20
              periodSeconds: 15
            }
          ]
        }
      ]
      scale: { minReplicas: 1, maxReplicas: 2 }
    }
  }
  dependsOn: [acrPull]
}

output registryName string = registry.name
output registryLoginServer string = registry.properties.loginServer
output frontendUrl string = frontendUrl
output backendApp string = names.backend
