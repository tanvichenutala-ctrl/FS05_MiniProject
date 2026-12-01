# FS07 implementation plan

1. Add pending-action and tool-call audit persistence with an Alembic migration.
2. Add authenticated, role-scoped ticket tools and a bounded deterministic mock agent.
3. Add proposal, approval, rejection, and audit endpoints. Approval is a separate user action and is not exposed as an MCP tool.
4. Build an official TypeScript MCP stdio server that calls the authenticated API.
5. Add a React agent panel for ticket questions, comment proposals, and approval decisions.
6. Add eight synthetic safety scenarios, backend/frontend checks, setup instructions, and architecture/spec traceability.

## Deferred

- Live OpenAI/Anthropic agent selection is deferred until an authorized provider key is available. No credential is needed for this implementation's mock mode.
