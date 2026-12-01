# FS07 Ticket MCP server

This is a local TypeScript MCP stdio server using the official MCP TypeScript server SDK. It exposes `search_tickets`, `get_ticket`, and `add_comment` against the authenticated FastAPI API.

`add_comment` is deliberately proposal-only. It calls `POST /agent/actions`; that endpoint creates a pending action and does not post a ticket comment. A human must use the authenticated UI's Approve button. The MCP server exposes no approval tool.

## Install and check

From `mcp-server/`:

```powershell
npm install
npm run typecheck
```

## Connect with MCP Inspector

1. Start FastAPI and the React app. Apply migrations through `0006_fs07_agent_tools` first.
2. Sign in through `/docs` using a synthetic account and copy the short-lived access token from `POST /auth/token`. Never commit or share it.
3. In a new PowerShell window, from `mcp-server/`, set the process-only values and launch Inspector:

```powershell
$env:TICKET_API_BASE_URL = "http://127.0.0.1:8000"
$env:TICKET_API_TOKEN = Read-Host "Paste the short-lived local bearer token"
npm run build
npx @modelcontextprotocol/inspector node .\dist\index.js
```

4. In Inspector, connect, open Tools, and call `search_tickets` or `get_ticket` with a ticket visible to that account.
5. Call `add_comment`. Confirm the tool returns a pending action and does not create a comment. Approve it in the authenticated React UI to write the comment.

The local bearer token expires after 20 minutes. If Inspector receives 401, get a new token and restart Inspector. Never put the token in this README, `.env.example`, screenshots, or Git.

## Mock-agent boundary

The FastAPI `/agent/ask` endpoint currently uses a deterministic mock planner so the project works without an LLM key. MCP tools can be inspected and called without a model API key. This does not prove a live LLM selected the correct tool or complete the OpenAI/Claude Agent SDK activities.
