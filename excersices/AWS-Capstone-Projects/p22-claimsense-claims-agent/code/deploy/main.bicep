// ClaimSense API on Azure Container Apps (minimal). Registry, managed environment, one container app.
// Names and references only: no secret values here or in any parameter file.
// Deploy: az deployment group create -g <rg> -f deploy/main.bicep -p namePrefix=... keyVaultName=... (see code/README.md)

@description('Short prefix for resource names. Lowercase letters and digits, 3 to 12 characters.')
@minLength(3)
@maxLength(12)
param namePrefix string

@description('Azure region. Defaults to the resource group location.')
param location string = resourceGroup().location

@description('Name of an existing Key Vault that holds the LLM API key. Name only, not a URL.')
param keyVaultName string

@description('Name of the secret in that Key Vault that holds the LLM API key.')
param llmApiKeySecretName string

@description('Tag of the API image pushed to the registry created below.')
param imageTag string

@description('Claude Haiku endpoint, as in .env.example. Configuration, not a secret.')
param haikuEndpoint string

@description('Claude Haiku deployment name. Configuration, not a secret.')
param haikuModelName string

@description('Path to the policy JSON inside the image.')
param policyPath string = '/app/policy.json'

var registryName = toLower('${namePrefix}acr${uniqueString(resourceGroup().id)}')

resource registry 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: registryName
  location: location
  sku: {
    name: 'Basic'
  }
  properties: {
    adminUserEnabled: false
  }
}

resource containerEnv 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: '${namePrefix}-env'
  location: location
  properties: {}
}

resource api 'Microsoft.App/containerApps@2024-03-01' = {
  name: '${namePrefix}-api'
  location: location
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    managedEnvironmentId: containerEnv.id
    configuration: {
      ingress: {
        external: true
        targetPort: 8000
        transport: 'auto'
      }
      registries: [
        {
          server: registry.properties.loginServer
          identity: 'system'
        }
      ]
      secrets: [
        {
          name: 'llm-api-key'
          keyVaultUrl: 'https://${keyVaultName}${environment().suffixes.keyvaultDns}/secrets/${llmApiKeySecretName}'
          identity: 'system'
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'claimsense-api'
          image: '${registry.properties.loginServer}/claimsense:${imageTag}'
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          env: [
            {
              name: 'AZURE_API_KEY'
              secretRef: 'llm-api-key'
            }
            {
              name: 'AZURE_HAIKU_ENDPOINT'
              value: haikuEndpoint
            }
            {
              name: 'AZURE_HAIKU_MODEL_NAME'
              value: haikuModelName
            }
            {
              name: 'POLICY_PATH'
              value: policyPath
            }
          ]
        }
      ]
      scale: {
        minReplicas: 0
        maxReplicas: 1  // one SQLite file: keep one replica until PostgreSQL (ADR-007)
      }
    }
  }
}

output apiFqdn string = api.properties.configuration.ingress.fqdn
output registryLoginServer string = registry.properties.loginServer
