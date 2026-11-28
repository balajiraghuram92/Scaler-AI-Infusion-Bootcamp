# p16 tour: every file, then one request end to end

Paths start from this `docs/` folder. The app lives in p15 and is referenced here, not copied. Read the p15 design first: [`../../p15-inventory-start-here/docs/DESIGN.md`](../../p15-inventory-start-here/docs/DESIGN.md).

## Part 1: one line per file in the p15 app

| File | Its job |
|---|---|
| [`app/__init__.py`](../../p15-inventory-start-here/code/app/__init__.py) | Package marker with a one-line docstring |
| [`app/api.py`](../../p15-inventory-start-here/code/app/api.py) | FastAPI app: `GET /health`, `POST /chat`, `GET /inventory/{sku}`, `POST /inventory` (added in p15's 27 Nov pass), the API key check, and building the repository and the agent at startup |
| [`app/ui.py`](../../p15-inventory-start-here/code/app/ui.py) | Gradio window: the chat box (sends each message to `/chat`) and the Lookup SKU panel (calls `GET /inventory/{sku}`) |
| [`app/core/__init__.py`](../../p15-inventory-start-here/code/app/core/__init__.py) | Package marker |
| [`app/core/config.py`](../../p15-inventory-start-here/code/app/core/config.py) | Loads `.env`, reads required variables, and raises if one is missing |
| [`app/core/llminfo.py`](../../p15-inventory-start-here/code/app/core/llminfo.py) | `get_llm` builds the Claude Haiku chat model on Azure AI Foundry; `enquire_llm` makes one call |
| [`app/agent/__init__.py`](../../p15-inventory-start-here/code/app/agent/__init__.py) | Package marker |
| [`app/agent/tools.py`](../../p15-inventory-start-here/code/app/agent/tools.py) | The four inventory tools (`check_stock`, `low_stock_items`, `draft_reorder`, `calculate_reorder`) as plain functions that return dicts and never raise |
| [`app/agent/reorder.py`](../../p15-inventory-start-here/code/app/agent/reorder.py) | The reorder maths in `Decimal`: reorder point, reorder now or not, quantity and days left. The tools call it, so the model never does the arithmetic |
| [`app/agent/graph.py`](../../p15-inventory-start-here/code/app/agent/graph.py) | The LangGraph loop (agent node and tools node), the four `@tool` wrappers in `make_tools`, the system prompt, and `ask_agent` |
| [`app/db/__init__.py`](../../p15-inventory-start-here/code/app/db/__init__.py) | Package marker |
| [`app/db/models.py`](../../p15-inventory-start-here/code/app/db/models.py) | SQLAlchemy tables: `products`, the `stock_movements` ledger, and `chat_log` |
| [`app/db/session.py`](../../p15-inventory-start-here/code/app/db/session.py) | Creates the PostgreSQL engine and session factory. Refuses non-PostgreSQL URLs and any URL without `sslmode` (27 Nov) |
| [`app/db/repository.py`](../../p15-inventory-start-here/code/app/db/repository.py) | Reads stock levels (one SQL query that sums movements per SKU), writes one `chat_log` row per turn, and upserts product reference data for `POST /inventory` |
| [`app/db/seed.py`](../../p15-inventory-start-here/code/app/db/seed.py) | Validates the fixture CSV and loads it into PostgreSQL, safely re-runnable. Runs as the admin login (`SEED_DATABASE_URL`), because it creates the tables |
| [`app/db/retention.py`](../../p15-inventory-start-here/code/app/db/retention.py) | Deletes `chat_log` rows older than 30 days. Runs under the retention role, which is the only role that can delete (27 Nov) |

### Part 1b: files at the root of p15's code folder

Review pass: these were missing from Part 1. Each file is listed once.

| File | Its job |
|---|---|
| [`README.md`](../../p15-inventory-start-here/code/README.md) | Setup, the offline test command, the live run, and the variable names |
| [`requirements.txt`](../../p15-inventory-start-here/code/requirements.txt) | Runtime packages for the API image: FastAPI, SQLAlchemy, LangGraph and the rest |
| [`requirements-ui.txt`](../../p15-inventory-start-here/code/requirements-ui.txt) | Runtime packages for the chat UI image only: Gradio and httpx |
| [`requirements-dev.txt`](../../p15-inventory-start-here/code/requirements-dev.txt) | The two runtime files plus pytest |
| [`pytest.ini`](../../p15-inventory-start-here/code/pytest.ini) | Sets the import root to `code/` and the test folder to `tests/` |
| [`.env.example`](../../p15-inventory-start-here/code/.env.example) | Variable names with empty values. Never a secret |
| [`.dockerignore`](../../p15-inventory-start-here/code/.dockerignore) | Keeps `.env`, `tests/` and caches out of the images |
| [`scripts/least_privilege.sql`](../../p15-inventory-start-here/code/scripts/least_privilege.sql) and [`scripts/seed_azure.sh`](../../p15-inventory-start-here/code/scripts/seed_azure.sh) | The two database roles and their grants (27 Nov), and the Azure seed command. Both run as the admin login, never from the app |

Tests and fixtures in p15 (`code/tests/`) and the deploy scripts (p17) are not part of the tour.

## Part 2: one request, end to end

The message is "Which items are low?". Each step names the file that does the work.

1. **Browser to Gradio.** The staff member types in the chat box. Gradio calls `ask(message, history)` in [`ui.py`](../../p15-inventory-start-here/code/app/ui.py).
2. **Gradio to FastAPI.** `ask` sends `POST /chat` with the JSON body `{"message": ...}` and the header `X-API-Key`, using `httpx` with a 60 s timeout.
3. **Auth.** [`api.py`](../../p15-inventory-start-here/code/app/api.py) runs `require_api_key`. It compares the header with the stored key using `hmac.compare_digest`. A wrong key stops here with 401.
4. **Validate and start the agent.** `chat` checks the body with `ChatIn` (1 to 1000 characters) and calls `ask_agent` in [`graph.py`](../../p15-inventory-start-here/code/app/agent/graph.py). The agent was built at startup, so this step does no setup work.
5. **Agent node.** LangGraph runs the `agent` node with the user message. It adds the system prompt and calls the model. The model is the `ChatAnthropic` object that [`llminfo.py`](../../p15-inventory-start-here/code/app/core/llminfo.py) created with `get_llm`, with the four tools bound.
6. **Model picks a tool.** The model returns an `AIMessage` whose `tool_calls` names `low_stock_items` with `limit=20`. The model chose the tool, not the user ID or any write.
7. **Route to tools.** The `route` function in `graph.py` sees the tool call and sends the state to the `tools` node (`ToolNode`). `ToolNode` calls the wrapper that `make_tools` created, which calls `low_stock_items(repo, limit)` in [`tools.py`](../../p15-inventory-start-here/code/app/agent/tools.py).
8. **Tool reads the database.** `low_stock_items` calls `repo.list_stock_levels()` in [`repository.py`](../../p15-inventory-start-here/code/app/db/repository.py). That runs one query: `products` LEFT JOIN `stock_movements`, `SUM(qty_change)` per SKU. The session comes from the engine in [`session.py`](../../p15-inventory-start-here/code/app/db/session.py), and the table shapes come from [`models.py`](../../p15-inventory-start-here/code/app/db/models.py). The rows go to PostgreSQL over TLS. `make_engine` refuses any URL without `sslmode=require` (p15 ADR-001, enforced in the 27 Nov pass).
9. **Tool shapes the answer.** Each row becomes a `StockLevel`. The tool keeps rows where `on_hand <= reorder_point`, sorts by shortfall, and returns `{"ok": true, "count": ..., "items": [...]}`. If step 8 had failed, the tool would return `{"ok": false, "error": {"code": "tool_failed", ...}}`, and the flow would continue.
10. **Result back to the model.** `ToolNode` wraps the dict in a `ToolMessage`. The graph routes back to the `agent` node, and the model writes the final answer in plain words.
11. **Loop ends.** The last message has no tool calls, so `route` returns END. `ask_agent` returns `{"reply": ..., "tools_called": ["low_stock_items"]}`. The loop may run at most 13 steps (`RECURSION_LIMIT` in `graph.py`: six tool rounds and one answer). If it had not ended by then, LangGraph would raise `GraphRecursionError`, and `api.py` would return 503.
12. **Reply to the browser.** `chat` returns `ChatOut` as JSON. `ask` reads `reply` and Gradio shows it in the chat window.

**Where the time goes (estimate, measure it in p15 Phase 7):** the two model calls (steps 5 and 10) dominate. The database query (step 8) is a few milliseconds on a warm connection. Cold start adds seconds if the container has scaled to zero.

**Where a write could happen, and does not:** no tool in step 7 writes. `draft_reorder` builds a dict and returns it. Nothing is stored. The only write on this path is the `chat_log` row, which `chat` writes before it returns the reply (step 12). `POST /inventory` changes product reference data, and it is not on this path. It never changes stock.

## Part 3: the site's AWS services, and the Azure equivalent in p15

The site (Project 16, part 1) explains each AWS service by its job. This project uses Azure, so each row names the Azure service that does the same job. The Azure names come from the site's own "Azure calls it" lines where it has them. The design choices are in [p15's DESIGN, course mapping](../../p15-inventory-start-here/docs/DESIGN.md#course-aws-to-azure-mapping) and [ADR-002](adr/ADR-002-azure-and-claude-instead-of-aws-and-openai.md). Nothing here is deployed by p16. Deploys are p17 and p18.

| Site service (AWS) | Its job on the site | Azure equivalent in p15 |
|---|---|---|
| Region and Availability Zones | Puts the stack in one region, across two zones | An Azure region with availability zones |
| VPC, subnets, internet gateway, route table | A private network with public and private address ranges | Azure Virtual Network (VNet) |
| Security groups | A firewall on each resource, allowing one hop from the one before it | Network security groups, plus the Container Apps ingress setting (internal or external) |
| ECR | A private store for container images | Azure Container Registry (ACR) |
| ECS on Fargate | Runs the containers without you managing servers | Azure Container Apps (see p15 ADR-003) |
| Application Load Balancer | The one public entry point, with health checks | Container Apps external ingress |
| Cloud Map private DNS | A private name (`backend`) for the backend's changing addresses | Not used by p15. The API has external ingress and is protected by the key (p15 DESIGN D9). A private name would need an internal-ingress design (p15 DESIGN section 12, item 2) |
| EFS and access point | A disk that outlives containers | Azure Files would be the equivalent. p15 does not use it: the data lives in PostgreSQL, and ADR-001 rejected SQLite on Azure Files, so no shared disk is needed |
| SSM Parameter Store | Encrypted secrets handed to containers at start-up | Azure Key Vault, read by secret reference (p15 DESIGN sections 3 and 8). The API and UI containers each read only the secrets they need |
| IAM roles | Permissions a service wears, with no password | Managed identity |
| CloudWatch Logs | Everything the containers print | Log Analytics |
| CloudFormation | A template that builds and deletes a stack | A resource group, built and deleted by the p17 Azure CLI scripts (p15 DESIGN section 3). p15 has no ARM or Bicep template |
| OpenAI `gpt-4o-mini` | The language model that picks tools | Claude Haiku through `get_llm` in `code/app/core/llminfo.py` (ADR-002) |

**Concept notes from the site, and where p15 shows them:**

- **Why split frontend from backend.** The site gives three reasons: security (the backend holds the keys and the database), replaceable front doors (a second client can reuse the backend), and independent sizing. Find where p15 keeps its key and database in `api.py` and `db/session.py`, and where the Gradio page calls the backend in `ui.py`.
- **The `@tool` docstring is part of the prompt.** The model reads each tool's name, types and docstring. A vague docstring makes the model pick the wrong tool. Read the docstrings of the four `@tool` wrappers in p15's `code/app/agent/graph.py` (`make_tools`) and ask: would a model choose the right tool from this text alone? The plain functions in `tools.py` have docstrings the model never sees.
- **Stateless backend.** The site's backend remembers nothing between requests. The client sends the history each time. Check in `ui.py` and `api.py` whether p15 does the same, and say which file you based that on.

## Part 4: check your understanding (the site's 8 questions)

Answer each one in your own words first. Each answer stays hidden until you open it.

1. The backend task crashes and the platform starts a new one. Are the products still in the database? Why?

   <details><summary>Answer</summary>

   Yes. The data is not in the container. p15 keeps it in PostgreSQL, a separate service (p15 ADR-001). The site keeps it on an EFS disk that the container mounts. Containers come and go; the data store stays.
   </details>

2. A learner runs `curl` to the backend's private name from a laptop and it fails. Why?

   <details><summary>Answer</summary>

   The private name resolves only inside the network. The backend also accepts traffic only from the frontend. This is intended. The site's `/health` check needs no API key, but it is still unreachable from outside.
   </details>

3. Which identity lets the platform read a secret before your Python code starts?

   <details><summary>Answer</summary>

   The platform's own identity, which pulls the image, writes logs and reads secrets. The site calls it the execution role. On Azure it is the Container Apps managed identity. The identity your running code wears is a separate one.
   </details>

4. The agent replies "Reorder 55 units of SKU002". About how many model calls did that take?

   <details><summary>Answer</summary>

   Three by the site's count: one call asks for the inventory tool, one asks for the calculator, and one writes the answer. The site's limit of 6 is a safety cap, not the count. p15's count can differ. Read its `graph.py` to check.
   </details>

5. Both services are set to zero running containers overnight. What are you still paying for?

   <details><summary>Answer</summary>

   The entry point and its addresses, plus the DNS zone. On the site this is about $1 a day for the load balancer. Stopping the containers turns off the engine, not the parking spot. Deleting the whole stack stops that too.
   </details>

6. A learner on an M3 MacBook skips the platform flag when building the image. What do they see?

   <details><summary>Answer</summary>

   The build works on the Mac, but the cloud runs x86 processors. The task starts and then stops with `exec format error`. The site's fix is `--platform linux/amd64`.
   </details>

7. Fifty store managers update stock at the same time. What is the first thing to change?

   <details><summary>Answer</summary>

   The single-file SQLite database, which allows one writer at a time and is slow over a network disk. Move to a database server. p15 already uses PostgreSQL, so only the database layer changes.
   </details>

8. Why does the backend check an API key if the network already blocks the internet?

   <details><summary>Answer</summary>

   Defence in depth. If a network rule is misconfigured one day, the key still blocks strangers. Each layer is independent, so one mistake does not become a breach.
   </details>
