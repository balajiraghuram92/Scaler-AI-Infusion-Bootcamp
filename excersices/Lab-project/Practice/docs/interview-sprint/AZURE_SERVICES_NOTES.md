# Azure services: where, why, cost (study notes, 11 Dec 2026)

Read this for the Azure services block in [MOCK_PLAN.md](MOCK_PLAN.md) §7. **Settled 11 Dec:** Azure AI Search did **not** replace anything. Production stayed on Postgres full text + pgvector → RRF → self-hosted BGE (the archive's Project 2 documents agree). Foundry IQ (preview from Nov 2025, GA reported around Build, mid-2026) was explored from ~Apr 2026 and not adopted before the engagement ended. Use §2 as concept knowledge and as "what we were evaluating", never as production.

## 1. Rerankers compared

| | **Azure AI Search semantic ranker** | **Cohere Rerank** (3.5 / v4 / v5) | **Self-hosted BGE cross-encoder** (what the finals say) |
|---|---|---|---|
| What it is | Microsoft's reranker (Bing-derived models) built into AI Search's query pipeline | A reranking model offered as an API (Cohere directly, or as a serverless model in Azure AI Foundry, or on AWS Bedrock) | Open-source cross-encoder you run on your own GPU or CPU |
| How you call it | One query flag: `queryType=semantic` on the same search request | A second call: send the query + candidate texts, get scores back | Your own service: same as Cohere, but you host it |
| Works with | Only results from an AI Search index | **Any** retriever (pgvector, Postgres, AI Search, Elasticsearch) | Any retriever |
| How many candidates | Top **50** of the hybrid results | Up to ~1,000 documents per call | Whatever you batch |
| Extras | Captions and highlighted answers; same index, same security filters | Strong multilingual; long documents; newer versions handle structured data | Full control; can fine-tune on your own data |
| Tuning | None (black box) | Choose model version | Fine-tune, change model, quantise |
| Cost shape | Per request, on top of the AI Search service's fixed hourly cost (Basic tier or higher) | Per search (one search ≈ query + up to 100 documents) | GPU hours + your team's operations time |

**Price (check the live page before quoting; these come from memory and search results, not a bill):**
- Semantic ranker: the first **1,000 requests a month are free**, then a pay-as-you-go rate per 1,000 requests on the Standard plan (historically about **$1 per 1,000**). The AI Search service itself is billed per search unit per hour, whether you query it or not. Source: [Azure AI Search pricing](https://azure.microsoft.com/pricing/details/search/), [semantic ranking](https://learn.microsoft.com/azure/search/semantic-ranking).
- Cohere Rerank: about **$2 per 1,000 searches** (Cohere's own price; the AWS Marketplace listing shows $0.002 per search unit). On Azure Foundry, Rerank 3.5 is also offered on managed compute at about **$3.50 per instance-hour**, and Rerank v5 Pro / Fast are listed at $0.05 / $0.02 (unit not shown in the search result). Sources: [Azure Cohere pricing](https://azure.microsoft.com/en-us/pricing/details/ai-foundry-models/cohere/), [Cohere Rerank v5 on Foundry](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/cohere-rerank-v5-is-now-available-in-microsoft-foundry/4566311).
- BGE self-hosted: no per-call price, but a GPU that runs all the time (or cold starts if it scales to zero) and someone to patch, monitor and scale it.

**Rough cost example (say "back of the envelope"):** 100,000 reranked queries a month → semantic ranker ≈ $100 + the service's fixed cost (which you already pay if AI Search is your index); Cohere ≈ $200; BGE ≈ one GPU instance for the month regardless of volume.

## 2. Why the semantic ranker (if we moved to Azure AI Search)

> "Once keyword and vector search moved into Azure AI Search, the semantic ranker was one flag on the same query: no extra network hop, no second service, no GPU for us to run. It gave real BM25 instead of Postgres `ts_rank`, and RRF was built in. Cohere Rerank is available in Foundry too, so staying in Azure wasn't the deciding factor. The deciding factor was having one managed pipeline with the same security filters."

**Be careful with "keep it all in one cloud":** Cohere Rerank is also sold inside Azure (Foundry serverless), with the data processed in Azure. So "staying in Azure" doesn't separate the two. The real differences are integration (same query, same index, same filters), operations (nothing to deploy) and cost shape.

**When Cohere wins (be ready for "why not Cohere?"):**
- Retrieval stays in pgvector / Postgres, so there's no AI Search index to attach a ranker to.
- You need more than 50 candidates, long documents, or stronger multilingual ranking.
- You want to pick or upgrade the model version yourself.

**Honest limits of the semantic ranker:** it only sees the top 50; you can't tune it; it's billed per query; it only works on AI Search indexes.

## 3. Security and compliance benefits of staying in Azure (true for any Azure-native service)
- **Entra ID + managed identity:** no API keys in code; role-based access to each index.
- **Private endpoints / VNet:** traffic stays off the public internet.
- **Data residency:** data stays in the chosen Azure region; covered by the client's existing Microsoft agreement (no new vendor review).
- **One audit trail:** Azure Monitor / diagnostic logs for search, models and databases in one place.
- **Index-level isolation:** a separate index per source matches our "separate stores, not filters" rule.

## 4. Other services to settle (where, when, why; one 30 s line each)
Azure OpenAI (+ Batch API) · Foundry / Foundry IQ (knowledge bases on top of AI Search agentic retrieval; announced around Nov 2025, claim only if used) · Azure AI Language PII · Document Intelligence · Azure Translator · Container Apps · Azure Database for PostgreSQL + pgvector · Entra ID + managed identity · Key Vault · LiteLLM · Langfuse.

## 5. Secrets and config: AWS way vs Azure way (learner asked 11 Dec)

| Job | AWS (what you remember) | Azure equivalent |
|---|---|---|
| Identity for the running app (no keys in code) | **IAM role** attached to the EC2 instance (instance profile) | **Managed identity** on the container app (system-assigned or user-assigned) |
| Permission to read secrets | IAM policy allowing `ssm:GetParameter` / `secretsmanager:GetSecretValue` | **Azure RBAC** role **Key Vault Secrets User** on the vault, given to that managed identity |
| Where secrets live | **Systems Manager (SSM) Parameter Store** or **Secrets Manager** (the "system something") | **Azure Key Vault** (secrets); **App Configuration** for non-secret settings |
| CI/CD signs in to the cloud without a stored password | GitHub Actions **OIDC** → assume an IAM role | GitHub Actions **OIDC** → `azure/login` with a **federated credential** on an Entra app or user-assigned identity (client ID, tenant ID, subscription ID; no secret) |
| How the app gets secrets at runtime | Pipeline renders `.env` from `.env.example` with values from SSM, then copies it onto the EC2 box | **No `.env` file in the cloud.** The container app has **secrets that reference Key Vault**; environment variables point at those secrets. Container Apps fetches them with its managed identity |
| Rotation | Update in SSM / Secrets Manager, re-run the pipeline or restart | Update in Key Vault; a versionless Key Vault reference picks up the new value (Container Apps refreshes it periodically); restart the revision to load it into environment variables |

**Best of all: no secret at all.** With managed identity, the app signs in directly to Azure OpenAI, Azure Database for PostgreSQL (Entra authentication), Storage and Key Vault. Key Vault is then only needed for third-party credentials: Jira and Slack tokens, LiteLLM virtual keys, the reranker token.

**Portal steps (Container Apps):**
1. Container app → **Identity** → System assigned → **On**.
2. Key Vault → **Access control (IAM)** → Add role assignment → **Key Vault Secrets User** → select the container app's identity.
3. Container app → **Secrets** → Add → type **Key Vault reference** → paste the secret URI (without a version, so it follows rotation) → identity = system assigned.
4. Container app → **Containers** → Edit → Environment variables → name `RERANKER_TOKEN`, source **Reference a secret** → pick it. Save, which creates a new revision.

**The Bicep shape (what the pipeline deploys; no secret values in the repo):**
```bicep
configuration: {
  secrets: [ {
    name: 'reranker-token'
    keyVaultUrl: 'https://<vault>.vault.azure.net/secrets/reranker-token'
    identity: 'system'
  } ]
}
template: { containers: [ {
  env: [
    { name: 'RERANKER_URL',   value: 'http://reranker.internal:8000' }  // plain config
    { name: 'RERANKER_TOKEN', secretRef: 'reranker-token' }              // from Key Vault
  ]
} ] }
```
The code is the same everywhere: `os.environ["RERANKER_TOKEN"]`. Locally it comes from `.env`; on Azure from Key Vault via the secret reference. (Alternative: read Key Vault directly in code with `DefaultAzureCredential` + `SecretClient`; fine, but the secret reference keeps the code cloud-agnostic.)

**Interview line:**
> "No secrets in code, images or the pipeline. The container app has a managed identity; anything Azure-native it reaches through Entra ID directly, and third-party tokens sit in Key Vault as secret references that Container Apps resolves at start. GitHub Actions deploys with OIDC, so there's no stored cloud credential either. On AWS it's the same pattern: an IAM role, SSM or Secrets Manager, and OIDC."
