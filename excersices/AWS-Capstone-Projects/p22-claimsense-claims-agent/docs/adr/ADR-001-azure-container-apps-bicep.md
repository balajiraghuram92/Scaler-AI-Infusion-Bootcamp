# ADR-001: Azure Container Apps with Bicep instead of ECS Fargate and Terraform

**Status:** Accepted (design only, not deployed).

**Context:** The course deploys ClaimSense on AWS with ECS Fargate and Terraform. The learner's cloud target is Azure, and the learner's IaC choice is Bicep (`TRIP_BUDDY_PLANNER_HANDOFF.md`, Phase 6). The app is one FastAPI container with a LangGraph graph, and it must scale to zero.

**Decision:** Host the API as one Azure Container App (Consumption plan, scale to zero). Store the image in Azure Container Registry. Read secrets from Key Vault by name in Container Apps secret references. Write infrastructure as Bicep in `code/deploy/main.bicep`.

**Alternatives rejected:**
- ECS Fargate with Terraform: the course path. Rejected because the target is Azure and Terraform would add a second IaC tool to learn for the same result.
- AKS: a Kubernetes cluster for one container is more operations than the app needs.
- Azure Functions: the SSE stream and the long-lived graph checkpoint fit a container better than a per-request function.

**Consequences:**
- Scale to zero means a cold start on the first claim. Accept it for a demo; measure it in the live phase.
- The reviewer's resume may hit a new instance. The state therefore lives in the Postgres checkpointer, not in the container. Limit: this code keeps state in memory; the Postgres checkpointer is the production design (DESIGN.md section 12, item 7).
- The Streamlit reviewer page is optional, **not built** in this code, and not part of the required deployment.
