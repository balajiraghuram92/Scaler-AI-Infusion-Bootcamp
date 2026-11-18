# Trip Buddy Project Handoff

This note captures the decisions and open work from the planning conversation so a new chat can continue without repeating the background.

## Project goal

Build the Trip Buddy chatbot from the AWS AI Capstone as a stronger implementation. The target is a chatbot that supports travel Q&A with retrieval-augmented generation (RAG), personalization, and agent/tool workflows. The project materials identified so far are:

- Practice code: [`excersices/Lab-project/Practice/app/`](./excersices/Lab-project/Practice/app/) (React UI) and [`excersices/Lab-project/Practice/api/`](./excersices/Lab-project/Practice/api/) (FastAPI); dependencies in [`requirements.txt`](./excersices/Lab-project/Practice/requirements.txt).
- Design summary: [`TRIP_BUDDY_DESIGN_SUMMARY.md`](./excersices/Lab-project/Practice/TRIP_BUDDY_DESIGN_SUMMARY.md).
- Course notes: [`excersices/Lab-project/Notes/Trip-Buddy/`](./excersices/Lab-project/Notes/Trip-Buddy/).
- Azure mapping guidance: [`AZURE_REPLACEMENTS.md`](./AZURE_REPLACEMENTS.md).

The existing material was described as having a Gradio chatbot, travel-related tools, RAG over travel information, an MCP server, and personalization work in later lessons. The code and notes still need a fresh inspection before implementation details are finalized.

## Current cloud direction

**Use Azure for the initial implementation, with managed services rather than a self-managed VM.** The user has an Azure trial account with $200 in credits and has now chosen the managed service tier. An AWS-first direction and then a single-VM direction were considered earlier; both are superseded. Do not continue with AWS or the VM as the target unless the user changes this decision.

Azure service priorities are guidance, not a mandatory checklist. Select a service only when it fits a project requirement and can be implemented properly. This instruction is also recorded in the repository's [`AGENTS.md`](./AGENTS.md).

## Decisions and preferences

- Use **PostgreSQL**, not SQLite.
- Use **pgvector** for vector storage if it fits the inspected code and corpus. pgvector is an extension; the cost is for the PostgreSQL compute, disk, and backups.
- Planned app hosting: **Azure Container Apps Consumption**, configured to scale to zero when idle where the app behavior permits.
- Planned database: **Azure Database for PostgreSQL Flexible Server** with pgvector, subject to confirming the actual free offer and eligible SKU in the user's account. This is managed PostgreSQL, so Azure handles more database operations than a VM-hosted PostgreSQL deployment.
- The embedding model is planned to use **DeepInfra**. This avoids loading the embedding model inside the app container, but DeepInfra is outside Azure; describe the design as Azure-hosted with an external embedding provider, not fully Azure-native.
- The chat model is planned to use an Azure model endpoint (Azure OpenAI was the discussed option); confirm the chosen deployment, region, quota, and credentials during implementation.
- The user previously considered a single Azure VM to combine the app and PostgreSQL, but selected managed services after creating an Azure trial account. Keep the VM approach only as a fallback if actual managed-service costs exceed the budget.
- The selected managed setup will usually cost more than co-locating the app and database on one VM after trial credits, but reduces server/database maintenance. Choose the smallest suitable tiers and set a budget alert before deploying.

## Azure learning priorities

The user highlighted these Azure areas as useful background for future work: Microsoft Foundry Agent Service, Azure AI Search / Foundry IQ, API Management as an AI/MCP gateway, Entra ID and managed identity/RBAC/private networking, Foundry evaluation/tracing and Application Insights, Azure AI Content Safety, Document Intelligence / Content Understanding, and deployment through Container Apps, Functions, or AKS.

These are **not all required for Trip Buddy**. Start with the smallest architecture that meets the chatbot, RAG, personalization, and deployment requirements. Consider Azure AI Search if the knowledge corpus or retrieval requirements justify a separate search service; consider Foundry Agent Service if a managed agent runtime fits the actual workflow. APIM, AKS, document services, and advanced governance should remain optional until requirements call for them.

## Cost notes already discussed

- Azure currently advertises **$200 in trial credit for 30 days**. The separate 12-month free-services program is limited to listed services and eligible new customers; it is not a blanket 12-month credit. Microsoft's offer page also notes that 12-month free services are not available to customers who sign up directly for pay-as-you-go in India or China; free-trial customers must move to pay-as-you-go within 30 days to continue receiving eligible 12-month services. Verify the user's account-specific offer and billing state before deployment. See [Azure free services](https://azure.microsoft.com/en-us/pricing/free-services/) and [Azure PostgreSQL pricing](https://azure.microsoft.com/en-us/pricing/details/postgresql/flexible-server/).
- Container Apps Consumption has a recurring monthly grant, per subscription: 180,000 vCPU-seconds, 360,000 GiB-seconds, and 2 million HTTP requests. It applies only to qualifying Container Apps usage, not PostgreSQL or model calls. See [Container Apps billing](https://learn.microsoft.com/en-us/azure/container-apps/billing).
- Do **not** assume PostgreSQL Flexible Server is covered by the 12-month free-services offer. The current public free-services catalog does not list PostgreSQL; confirm in the Azure account. The pricing page currently lists B1ms compute at about **US$12.41/month** before storage, backups, region differences, and other charges.
- The credit and free allowances may not cover Azure OpenAI usage, DeepInfra usage, PostgreSQL after any eligible offer, registry, logs, backup, or network costs. Configure budget alerts and review Cost Management after provisioning.

## Work completed so far

- Discussed the expected product: a chatbot with RAG and personalization, plus tool/agent functionality from the course material.
- Compared AWS and Azure service directions and recorded the Azure-focused service priorities in [`AZURE_REPLACEMENTS.md`](./AZURE_REPLACEMENTS.md).
- Discussed database and hosting options: PostgreSQL over SQLite; managed PostgreSQL/Container Apps versus a lower-cost self-managed VM; and the memory implications of local versus hosted embeddings.
- **No Trip Buddy application code or Azure resources have been implemented or provisioned as part of this planning.** The `.env` file was referenced but its secret values are not included in this handoff.

## Suggested next steps

1. Re-read the Trip Buddy notes, requirements, and source code. Map the actual chat model, embedding model, vector store, database schema, tools/MCP flow, and personalization behavior before editing.
2. Confirm the initial Azure region and inspect available low-cost VM sizes, trial eligibility, disk, and public IP costs. Add a budget alert before creating billable resources.
3. Confirm the actual free-service eligibility, subscription state, Azure region, Container Apps Consumption configuration, and PostgreSQL SKU. Recheck all-in pricing, especially PostgreSQL storage/backups and what happens after the 30-day credit period.
4. Replace SQLite and the current vector store with PostgreSQL/pgvector cleanly; make the embedding provider configurable and rebuild vectors when changing embedding models. Ensure the vector column dimension matches the selected model.
5. Deploy the app to Container Apps and connect it securely to managed PostgreSQL. Keep credentials out of source control and use managed identity for Azure access where supported.
6. Verify the full Trip Buddy flows: normal chat, retrieval and citations, tool execution/MCP, personalization, persistence across restarts, and error handling.
7. Add Azure-native services only when requirements justify them. Keep provider integrations and configuration isolated enough that later changes (including an Azure-native embedding service) do not require rewriting the whole chatbot.

## Handoff instruction for the next chat

Start by reading this file, [`AZURE_REPLACEMENTS.md`](./AZURE_REPLACEMENTS.md), the Trip Buddy [`requirements.txt`](./excersices/Lab-project/Practice/requirements.txt), the notes folder, and the actual source code. Then implement the managed Azure path—Container Apps Consumption + PostgreSQL Flexible Server with pgvector—based on what the repository really contains. Verify free-tier eligibility before relying on it. Do not read or print secret values from `.env`.
