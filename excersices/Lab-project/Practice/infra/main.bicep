targetScope = 'resourceGroup'

@description('Azure region for all resources (defaults to resource group location).')
param location string = resourceGroup().location

@description('Environment suffix used in resource names (e.g. dev, staging, prod).')
@maxLength(10)
param envName string = 'dev'

@description('Alphanumeric lowercase prefix for resource names.')
@minLength(3)
@maxLength(16)
param namePrefix string = 'tripbuddy'

@description('Set false for initial Step-1 infra bootstrap before container images are built in ACR.')
param deployApps bool = true

@description('Set false to deploy only backend services (api external, web skipped) while frontend is under development.')
param deployWeb bool = true

@description('Container image tag pushed to ACR (typically GitHub commit SHA).')
param imageTag string = 'latest'

@description('Image tag for the web dashboard. Defaults to imageTag; a backend-only deploy passes the tag web already runs.')
param webImageTag string = imageTag

@description('Region for PostgreSQL Flexible Server only. Verified with a real Standard_B1ms create probe (eastus and eastus2 returned restricted/SkuNotAvailable on this subscription).')
param pgLocation string = 'centralus'

@description('Availability zone for PostgreSQL (verified working in the probe).')
param pgZone string = '1'

@description('PostgreSQL Flexible Server administrator login name.')
param pgAdminUser string = 'pgadmin'

@secure()
@description('PostgreSQL Flexible Server administrator password.')
param pgAdminPassword string

@description('Azure OpenAI base endpoint URL for embeddings.')
param azureOpenAiEndpoint string = ''

@description('Azure OpenAI embedding deployment name.')
param azureOpenAiEmbedDeployment string = 'text-embedding-3-small'

@description('Azure OpenAI API version.')
param azureOpenAiApiVersion string = '2024-10-21'

@description('Azure AI Foundry endpoint for Claude Haiku (strip /v1/messages if present; handled in core/llminfo.py).')
param azureHaikuEndpoint string = ''

@description('Azure AI Foundry model/deployment name for Claude Haiku.')
param azureHaikuModelName string = ''

@secure()
@description('Azure AI Foundry API key for embeddings and chat LLM.')
param azureApiKey string = ''

@secure()
@description('Admin API key protecting POST /api/bots/trip-buddy/admin/ingest.')
param adminApiKey string = ''

@secure()
@description('Shared A2A secret protecting booking-agent POST /tasks/send.')
param bookingAgentSecret string = ''

@secure()
@description('Bearer key between api and mcp-tools (streamable HTTP). Must be non-empty when deploying apps.')
param mcpApiKey string = ''

@secure()
@description('Optional LangSmith API key for tracing (leave empty to disable).')
param langsmithApiKey string = ''

@description('LangSmith project name when tracing is enabled.')
param langsmithProject string = 'trip-buddy'

var suffix = uniqueString(resourceGroup().id, envName)
var cleanPrefix = toLower(replace(replace(namePrefix, '-', ''), '_', ''))
var cleanEnv = toLower(replace(replace(envName, '-', ''), '_', ''))

var acrName = take('${cleanPrefix}${cleanEnv}${suffix}', 50)
var kvName = take('kv-${cleanPrefix}-${cleanEnv}-${take(suffix, 6)}', 24)
var logAnalyticsName = '${cleanPrefix}-law-${cleanEnv}-${take(suffix, 6)}'
var appInsightsName = '${cleanPrefix}-appi-${cleanEnv}-${take(suffix, 6)}'
var acaEnvName = '${cleanPrefix}-env-${cleanEnv}-${take(suffix, 6)}'
var pgServerName = '${cleanPrefix}-pg-${cleanEnv}-${take(suffix, 6)}'
var uamiName = '${cleanPrefix}-uami-${cleanEnv}'

var acrPullRoleId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7f951dda-4ed3-4680-a7ca-43fe172d538d')

var databaseUrl = 'postgresql+psycopg://${pgAdminUser}:${uriComponent(pgAdminPassword)}@${pgServer.properties.fullyQualifiedDomainName}:5432/trip_buddy?sslmode=require'
var apiImage = '${acr.properties.loginServer}/trip-buddy-api:${imageTag}'
var webImage = '${acr.properties.loginServer}/trip-buddy-web:${webImageTag}'

// Shared Managed Identity for ACR pull & future Azure RBAC
resource uami 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: uamiName
  location: location
}

resource acr 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: acrName
  location: location
  sku: {
    name: 'Basic'
  }
  properties: {
    adminUserEnabled: false
  }
}

resource uamiAcrPull 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: acr
  name: guid(acr.id, uami.id, acrPullRoleId)
  properties: {
    roleDefinitionId: acrPullRoleId
    principalId: uami.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: logAnalyticsName
  location: location
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
  }
}

resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: appInsightsName
  location: location
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logAnalytics.id
  }
}

resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: kvName
  location: location
  properties: {
    sku: {
      family: 'A'
      name: 'standard'
    }
    tenantId: subscription().tenantId
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 7
  }
}

resource pgServer 'Microsoft.DBforPostgreSQL/flexibleServers@2023-12-01-preview' = {
  name: pgServerName
  location: pgLocation
  sku: {
    name: 'Standard_B1ms'
    tier: 'Burstable'
  }
  properties: {
    availabilityZone: pgZone
    version: '16'
    administratorLogin: pgAdminUser
    administratorLoginPassword: pgAdminPassword
    storage: {
      storageSizeGB: 32
      autoGrow: 'Enabled'
    }
    backup: {
      backupRetentionDays: 7
      geoRedundantBackup: 'Disabled'
    }
    highAvailability: {
      mode: 'Disabled'
    }
  }
}

// 0.0.0.0-0.0.0.0 = "Allow public access from any Azure service" (any tenant). Fine for a dev
// sandbox; replace with VNet integration / private endpoint before real data (Phase 6c).
resource pgAllowAzure 'Microsoft.DBforPostgreSQL/flexibleServers/firewallRules@2023-12-01-preview' = {
  parent: pgServer
  name: 'AllowAzureServices'
  properties: {
    startIpAddress: '0.0.0.0'
    endIpAddress: '0.0.0.0'
  }
}

// PostgreSQL child resources are chained with dependsOn: Flexible Server rejects
// concurrent configuration/database/firewall updates with ServerIsBusy.
resource pgExtensions 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2023-12-01-preview' = {
  parent: pgServer
  name: 'azure.extensions'
  dependsOn: [
    pgAllowAzure
  ]
  properties: {
    value: 'vector'
    source: 'user-override'
  }
}

resource pgRequireSsl 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2023-12-01-preview' = {
  parent: pgServer
  name: 'require_secure_transport'
  dependsOn: [
    pgExtensions
  ]
  properties: {
    value: 'on'
    source: 'user-override'
  }
}

resource pgDatabase 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2023-12-01-preview' = {
  parent: pgServer
  name: 'trip_buddy'
  dependsOn: [
    pgRequireSsl
  ]
  properties: {
    charset: 'UTF8'
    collation: 'en_US.utf8'
  }
}

resource acaEnv 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: acaEnvName
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalytics.properties.customerId
        sharedKey: logAnalytics.listKeys().primarySharedKey
      }
    }
  }
}

// 1. MCP Tools Server (internal only, port 8002)
resource mcpToolsApp 'Microsoft.App/containerApps@2024-03-01' = if (deployApps) {
  name: 'mcp-tools'
  location: location
  dependsOn: [
    uamiAcrPull
    pgExtensions
    pgRequireSsl
    pgDatabase
  ]
  identity: {
    type: 'SystemAssigned,UserAssigned'
    userAssignedIdentities: {
      '${uami.id}': {}
    }
  }
  properties: {
    managedEnvironmentId: acaEnv.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: false
        targetPort: 8002
        transport: 'auto'
      }
      registries: [
        {
          server: acr.properties.loginServer
          identity: uami.id
        }
      ]
      secrets: concat(
        [
          {
            name: 'database-url'
            value: databaseUrl
          }
        ],
        !empty(azureApiKey)
          ? [
              {
                name: 'azure-api-key'
                value: azureApiKey
              }
            ]
          : [],
        !empty(mcpApiKey)
          ? [
              {
                name: 'mcp-api-key'
                value: mcpApiKey
              }
            ]
          : []
      )
    }
    template: {
      containers: [
        {
          name: 'mcp-tools'
          image: apiImage
          command: [
            'python'
            'mcp_tools/server.py'
          ]
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
          env: concat(
            [
              { name: 'DATABASE_URL', secretRef: 'database-url' }
              { name: 'MCP_TRANSPORT', value: 'streamable-http' }
              { name: 'MCP_HOST', value: '0.0.0.0' }
              { name: 'MCP_PORT', value: '8002' }
              { name: 'AZURE_OPENAI_ENDPOINT', value: azureOpenAiEndpoint }
              { name: 'AZURE_OPENAI_EMBED_DEPLOYMENT', value: azureOpenAiEmbedDeployment }
              { name: 'AZURE_OPENAI_API_VERSION', value: azureOpenAiApiVersion }
              { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: appInsights.properties.ConnectionString }
            ],
            !empty(azureApiKey) ? [{ name: 'AZURE_API_KEY', secretRef: 'azure-api-key' }] : [],
            !empty(mcpApiKey) ? [{ name: 'MCP_API_KEY', secretRef: 'mcp-api-key' }] : []
          )
          probes: [
            {
              type: 'Readiness'
              httpGet: { path: '/healthz', port: 8002 }
              initialDelaySeconds: 2
              periodSeconds: 3
            }
          ]
        }
      ]
      scale: {
        minReplicas: 0
        maxReplicas: 2
      }
    }
  }
}

// 2. A2A Booking Agent (internal only, port 8001)
resource bookingAgentApp 'Microsoft.App/containerApps@2024-03-01' = if (deployApps) {
  name: 'booking-agent'
  location: location
  dependsOn: [
    uamiAcrPull
    pgExtensions
    pgRequireSsl
    pgDatabase
  ]
  identity: {
    type: 'SystemAssigned,UserAssigned'
    userAssignedIdentities: {
      '${uami.id}': {}
    }
  }
  properties: {
    managedEnvironmentId: acaEnv.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: false
        targetPort: 8001
        transport: 'auto'
      }
      registries: [
        {
          server: acr.properties.loginServer
          identity: uami.id
        }
      ]
      secrets: concat(
        [
          {
            name: 'database-url'
            value: databaseUrl
          }
        ],
        !empty(bookingAgentSecret)
          ? [
              {
                name: 'booking-agent-secret'
                value: bookingAgentSecret
              }
            ]
          : []
      )
    }
    template: {
      containers: [
        {
          name: 'booking-agent'
          image: apiImage
          command: [
            'uvicorn'
            'booking_agent.main:app'
            '--host'
            '0.0.0.0'
            '--port'
            '8001'
          ]
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
          env: concat(
            [
              { name: 'DATABASE_URL', secretRef: 'database-url' }
              { name: 'BOOKING_AGENT_PUBLIC_URL', value: 'https://booking-agent.internal.${acaEnv.properties.defaultDomain}' }
              { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: appInsights.properties.ConnectionString }
            ],
            !empty(bookingAgentSecret) ? [{ name: 'BOOKING_AGENT_SECRET', secretRef: 'booking-agent-secret' }] : []
          )
          probes: [
            {
              type: 'Readiness'
              httpGet: { path: '/health', port: 8001 }
              initialDelaySeconds: 2
              periodSeconds: 3
            }
          ]
        }
      ]
      scale: {
        minReplicas: 0
        maxReplicas: 2
      }
    }
  }
}

// 3. Trip Buddy FastAPI API (external when deployWeb=false, internal when web sits in front)
resource apiApp 'Microsoft.App/containerApps@2024-03-01' = if (deployApps) {
  name: 'api'
  location: location
  dependsOn: [
    uamiAcrPull
    pgExtensions
    pgRequireSsl
    pgDatabase
  ]
  identity: {
    type: 'SystemAssigned,UserAssigned'
    userAssignedIdentities: {
      '${uami.id}': {}
    }
  }
  properties: {
    managedEnvironmentId: acaEnv.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: !deployWeb
        targetPort: 8000
        transport: 'auto'
      }
      registries: [
        {
          server: acr.properties.loginServer
          identity: uami.id
        }
      ]
      secrets: concat(
        [
          {
            name: 'database-url'
            value: databaseUrl
          }
        ],
        !empty(azureApiKey) ? [{ name: 'azure-api-key', value: azureApiKey }] : [],
        !empty(adminApiKey) ? [{ name: 'admin-api-key', value: adminApiKey }] : [],
        !empty(bookingAgentSecret) ? [{ name: 'booking-agent-secret', value: bookingAgentSecret }] : [],
        !empty(mcpApiKey) ? [{ name: 'mcp-api-key', value: mcpApiKey }] : [],
        !empty(langsmithApiKey) ? [{ name: 'langsmith-api-key', value: langsmithApiKey }] : []
      )
    }
    template: {
      containers: [
        {
          name: 'api'
          image: apiImage
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          env: concat(
            [
              { name: 'DATABASE_URL', secretRef: 'database-url' }
              { name: 'USE_MCP', value: 'true' }
              { name: 'MCP_SERVER_URL', value: 'https://${mcpToolsApp.properties.configuration.ingress.fqdn}/mcp' }
              { name: 'BOOKING_AGENT_URL', value: 'https://${bookingAgentApp.properties.configuration.ingress.fqdn}' }
              { name: 'AZURE_OPENAI_ENDPOINT', value: azureOpenAiEndpoint }
              { name: 'AZURE_OPENAI_EMBED_DEPLOYMENT', value: azureOpenAiEmbedDeployment }
              { name: 'AZURE_OPENAI_API_VERSION', value: azureOpenAiApiVersion }
              { name: 'AZURE_HAIKU_ENDPOINT', value: azureHaikuEndpoint }
              { name: 'AZURE_HAIKU_MODEL_NAME', value: azureHaikuModelName }
              { name: 'LANGSMITH_TRACING', value: !empty(langsmithApiKey) ? 'true' : 'false' }
              { name: 'LANGSMITH_PROJECT', value: langsmithProject }
              { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: appInsights.properties.ConnectionString }
              { name: 'NPS_SURVEY_PATH', value: '/app/bots/nps_analyst/data/nps_survey_fictional.csv' }
            ],
            !empty(azureApiKey) ? [{ name: 'AZURE_API_KEY', secretRef: 'azure-api-key' }] : [],
            !empty(adminApiKey) ? [{ name: 'ADMIN_API_KEY', secretRef: 'admin-api-key' }] : [],
            !empty(bookingAgentSecret) ? [{ name: 'BOOKING_AGENT_SECRET', secretRef: 'booking-agent-secret' }] : [],
            !empty(mcpApiKey) ? [{ name: 'MCP_API_KEY', secretRef: 'mcp-api-key' }] : [],
            !empty(langsmithApiKey) ? [{ name: 'LANGSMITH_API_KEY', secretRef: 'langsmith-api-key' }] : []
          )
          probes: [
            {
              type: 'Readiness'
              httpGet: { path: '/api/health', port: 8000 }
              initialDelaySeconds: 10
              periodSeconds: 10
            }
          ]
        }
      ]
      scale: {
        minReplicas: 0
        maxReplicas: 3
      }
    }
  }
}

// 4. React + nginx Web Frontend (deployed once dashboard is ready)
resource webApp 'Microsoft.App/containerApps@2024-03-01' = if (deployApps && deployWeb) {
  name: 'web'
  location: location
  dependsOn: [
    uamiAcrPull
  ]
  identity: {
    type: 'SystemAssigned,UserAssigned'
    userAssignedIdentities: {
      '${uami.id}': {}
    }
  }
  properties: {
    managedEnvironmentId: acaEnv.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        targetPort: 80
        transport: 'auto'
      }
      registries: [
        {
          server: acr.properties.loginServer
          identity: uami.id
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'web'
          image: webImage
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
          env: [
            {
              name: 'API_UPSTREAM'
              value: 'https://${apiApp.properties.configuration.ingress.fqdn}'
            }
          ]
        }
      ]
      scale: {
        minReplicas: 0
        maxReplicas: 2
      }
    }
  }
}

output acrName string = acr.name
output acrLoginServer string = acr.properties.loginServer
output postgresServerName string = pgServer.name
output postgresFqdn string = pgServer.properties.fullyQualifiedDomainName
output keyVaultName string = keyVault.name
output appInsightsName string = appInsights.name
output apiUrl string = deployApps ? 'https://${apiApp.properties.configuration.ingress.fqdn}' : ''
output webUrl string = (deployApps && deployWeb) ? 'https://${webApp.properties.configuration.ingress.fqdn}' : ''
