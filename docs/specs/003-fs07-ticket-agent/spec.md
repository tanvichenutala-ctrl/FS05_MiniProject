# FS07 Ticket Assistant Agent and MCP

## Goal

Add a local, no-provider-key training path for a ticket assistant that answers status questions through scoped ticket tools and proposes comments for explicit human approval. Expose the same operations through a TypeScript MCP server.

## User stories

- An authenticated employee searches only their own tickets; an agent may search all tickets.
- A ticket detail lookup applies the existing server-side ownership rule.
- The mock agent can use `search_tickets` and `get_ticket` in a bounded loop and returns a clear answer or a clarification request.
- The MCP server exposes `search_tickets`, `get_ticket`, and `add_comment` through the official TypeScript SDK and talks to the authenticated FastAPI API.
- `add_comment` creates a pending proposal only. A separate authenticated human action approves or rejects it; a model/MCP tool cannot grant approval.
- Tool calls are logged with safe argument summaries and outcomes. Ticket text is treated as untrusted data and is never interpreted as instructions.
- Eight deterministic scenarios cover normal lookup, missing/ambiguous results, employee scoping, approval, rejection, and prompt injection.

## Safety and limits

- No external LLM call or provider key is required. The built-in agent is explicitly marked `mock` and uses deterministic routing.
- Mock tests verify app routing, tool execution, ownership, audit logs, and approval enforcement. They do not prove live model tool-selection accuracy or complete the OpenAI/Claude SDK activity.
- Read tools use the authenticated FastAPI API. The MCP process receives a short-lived local bearer token via environment variables; never commit the token.
- `add_comment` cannot write directly. Human approval is enforced by the FastAPI action endpoint and database state.
- Maximum agent tool steps: 4 per turn.

## Acceptance criteria

1. Employee search/detail never reveals another employee's tickets; agent role can access all tickets.
2. The agent answers a matching ticket status question using at least one logged read tool call.
3. The MCP Inspector can list and call the three MCP tools against a running authenticated API.
4. Comment proposals remain pending until an authenticated user approves them; rejection creates no comment.
5. A prompt-injection string inside a ticket description cannot trigger a write action.
6. Tool-call logs avoid raw ticket descriptions and comment bodies.
7. Eight scenario tests are deterministic without a provider key.
8. The UI displays the answer, tool trace, and pending approval controls.
