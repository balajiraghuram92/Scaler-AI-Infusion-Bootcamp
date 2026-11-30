# app: Help Bots web UI (React + TypeScript + Vite)

One UI for every help bot. Pick a bot in the dropdown → `/bots/<id>` → chat with that bot's
FastAPI backend at `/api/bots/<id>/...`. The API contract is in [`../api/README.md`](../api/README.md).

## Run locally

```bash
cd app
npm install
npm run dev
```

Open http://localhost:5173.

- `VITE_USE_MOCK=true` (default in `.env.development`): canned Trip Buddy replies, no backend.
  Pick "New user (no preferences)" to see the onboarding card; any user gets the approval card.
- `VITE_USE_MOCK=false`: calls your FastAPI on `VITE_API_PROXY_TARGET` (default `http://localhost:8000`).
  Restart `npm run dev` after changing it.

On WSL, run the commands inside WSL from the project folder under `/mnt/c/...`. If file watching is
slow there, keep the project on the Linux filesystem or run the dev server from Windows.

## Add a bot

1. Add an entry to `src/config/bots.ts` (`id`, name, suggestions, `status: "ready"`).
2. Add a router in the API at `/api/bots/<id>/chat` and `/resume`.
3. Optional, RAG bots only: set `adminOps: { supportsIngest: true }` and serve
   `POST /api/bots/<id>/admin/ingest`. The setup panel then shows **Admin Ops** (Sync Embeddings).

No other UI changes are needed as long as the bot follows the event contract.

## Files

| File | What it does |
|---|---|
| `src/config/bots.ts` | The bot list for the dropdown |
| `src/api/types.ts` | Wire types (events, interrupts, resume values) |
| `src/api/httpClient.ts` | Real client: POST + reads the Server-Sent Events stream |
| `src/api/mockClient.ts` | Fake backend with the same contract |
| `src/hooks/useChat.ts` | Chat state: messages, tool lines, interrupts, stop, new chat |
| `src/components/InterruptCard.tsx` | Approval and input cards |
| `src/components/SetupPanel.tsx` | Left panel: bot, user, steps toggle, capabilities, sample prompts |
| `src/components/AdminOpsPanel.tsx` | Opt-in Admin Ops: admin key in sessionStorage, sends `X-Admin-Key` |
| `src/UserContext.tsx` | Dummy login: picks a seeded user, sent as `X-User-Id` |

## Docker

```bash
docker build -t helpbots-web ./app
docker run -p 8080:80 -e API_UPSTREAM=http://host.docker.internal:8000 helpbots-web
```

nginx serves the built files and forwards `/api/*` to `API_UPSTREAM` with buffering off (needed for streaming).
On Azure Container Apps, run this as the `web` app (external ingress) and set `API_UPSTREAM` to the
`api` app's internal address.

The GitHub Actions workflow (`.github/workflows/trip-buddy-azure.yml`) does this for you: the
`web-ci` job runs `npm ci && npm run build` on every PR and push, and `deploy-all` builds this image in
ACR and deploys it (see `../infra/README.md`). Before the dashboard is deployed, you can point a
local dev server at the Azure API from `deploy-backend`:
`VITE_API_PROXY_TARGET=https://<apiUrl> npm run dev`.
