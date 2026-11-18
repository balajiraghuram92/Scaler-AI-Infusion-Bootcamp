# Azure replacement guide

## When to use this document

Use this guide when the user asks **“what are the replacements on Azure?”**, requests an AWS-to-Azure mapping, or asks which Azure services fit this project. First inspect the current code and requirements, then use this guide to choose relevant Azure options.

## How to apply the priorities

These priorities describe areas that are valuable to learn for Azure AI roles. They are **not a required checklist for every project**, and there is no guarantee that any particular service needs to be included in Trip Buddy.

Include a service when a project requirement calls for its capability and the service is a suitable choice that can be implemented properly. If the requirement can be met more simply with the existing architecture, keep the simpler approach and explain the tradeoff. When a service is needed and is a good fit, implement it properly rather than adding a superficial placeholder.

## Azure-specific areas by learning priority

| Area | Priority | Consider it when |
|---|---|---|
| Microsoft Foundry Agent Service | Very high | The product needs managed agent hosting, agent orchestration, or a Foundry-based agent lifecycle. |
| Azure AI Search / Foundry IQ | Very high | The RAG corpus, ingestion needs, filtering, hybrid retrieval, or managed search requirements justify a search service. |
| Azure API Management as an AI and MCP gateway | Very high | APIs or remote MCP servers need a governed, secured gateway. |
| Microsoft Entra ID, Managed Identity, RBAC, and private networking | Very high | The application accesses Azure resources or handles user and service authorization, especially after deployment. |
| Foundry evaluation, tracing, and Application Insights | Very high | The project needs repeatable quality evaluation, production traces, or operational monitoring. |
| Azure AI Content Safety | High | The product's user content or generated content needs safety checks, prompt-injection protections, or red-team evaluation. |
| Azure Document Intelligence / Content Understanding | Medium-high | The application must ingest PDFs, scans, forms, or other complex documents. |
| Deployment through Container Apps, Functions, or AKS | High for APIs and microservices; AKS is medium | Choose a host based on runtime and scaling requirements; use AKS when Kubernetes is specifically justified. |
| Azure Machine Learning, MLflow, model registry, and managed endpoints | Medium | The project trains, registers, deploys, or operates custom ML models. |

## How to read job requirements

| Job requirement | Azure implementation areas to consider | Priority |
|---|---|---|
| Agentic AI and multi-agent workflows | Microsoft Foundry Agent Service, Microsoft Agent Framework, LangGraph | Very high |
| MCP server architecture | Foundry toolboxes, remote MCP servers, Azure API Management AI gateway | Very high |
| Enterprise RAG | Azure AI Search / Foundry IQ, Blob Storage, SharePoint ingestion, hybrid retrieval | Very high |
| Security, authorization, and governance | Entra ID, Managed Identity, RBAC, Key Vault, Private Endpoints | Very high |
| Evaluation and monitoring | Foundry Evaluations, tracing, Azure Monitor, Application Insights, OpenTelemetry | Very high |
| APIs and microservices | FastAPI, Azure Container Apps, Azure Functions, API Management | High |
| Responsible AI | Azure AI Content Safety, Prompt Shields, evaluation, red-teaming | High |
| Document ingestion | Azure Document Intelligence and Content Understanding | Medium-high |
| Production ML pipelines | Azure Machine Learning, MLflow, model registry, managed endpoints | Medium |
| Kubernetes | AKS | Medium, unless a project explicitly requires it |

## Trip Buddy context and mapping

The capstone is AWS-themed, but the Trip Buddy notes currently use a mixture of provider-neutral and local components: LangChain `ChatOpenAI`, local Hugging Face embeddings, Chroma, SQLite, and Gradio. The Bedrock variables in the repository's `.env` are not consumed by the inspected Trip Buddy scripts. Check the actual target code before describing a component as AWS-specific.

| Trip Buddy capability | Azure direction | Decision rule |
|---|---|---|
| Chat model and tool calling | Azure OpenAI model deployment, configured through the compatible LangChain integration | Select a deployed model that supports the needed tool-calling and structured-output behavior. Keep the existing agent loop if it meets requirements. |
| Destination, stay, and cost data | PostgreSQL; use Azure Database for PostgreSQL if the database is hosted on Azure | PostgreSQL is the project choice. Keep database access behind a repository/service layer and scope user data by group or user. |
| RAG travel tips and personalized episodic memories | PostgreSQL with a vector extension, or Azure AI Search | Prefer the selected PostgreSQL architecture for a modest corpus. Choose AI Search / Foundry IQ when managed ingestion, hybrid search, or enterprise-scale retrieval is required. Do not add both without a concrete need. |
| Embeddings | Keep the existing local Hugging Face model initially, or use an Azure embedding deployment | Switching embedding models requires regenerating stored vectors and checking vector dimensions. |
| Personalization | Persist semantic facts, past-trip memories, and planning preferences with user/group isolation | Do not use one global memory store for all users. Add explicit save, update, and forget behavior when required by the product. |
| MCP tools | Keep the MCP protocol; use an Azure-hosted remote server and APIM gateway only when remote access or governance is needed | A local stdio MCP server is suitable during local development. Azure does not require replacing MCP itself. |
| UI and API | Keep Gradio for the learning prototype; consider FastAPI and Container Apps or Functions if API deployment is a requirement | Choose a hosting model from runtime and scaling requirements. Do not select AKS by default. |
| Security and secrets | Entra ID, Managed Identity, RBAC, Key Vault, and private networking as deployment needs require | Prefer workload identity for deployed Azure-to-Azure access; keep local development configuration separate. |
| Evaluation and monitoring | Foundry evaluations/tracing and Azure Monitor/Application Insights | Add the level of evaluation and monitoring needed to demonstrate quality and operate the deployed app. |
| Document ingestion | Document Intelligence / Content Understanding, with Blob Storage if file storage is needed | Add only if Trip Buddy must ingest files such as PDFs or scans; the current hard-coded travel notebook alone does not require it. |

## Recommended decision sequence

1. Read the implementation and identify the actual cloud-specific calls, local services, and provider-neutral code.
2. Write down the required user behavior and deployment constraints.
3. Map each requirement to the smallest suitable Azure service set; keep existing components that already fit.
4. Include higher-priority Azure areas only when their capability is needed and the implementation can be completed properly.
5. Verify current Azure service availability, SDKs, model capabilities, and deployment configuration before changing code.
6. Explain which Azure services were selected, which were left out, and why.
