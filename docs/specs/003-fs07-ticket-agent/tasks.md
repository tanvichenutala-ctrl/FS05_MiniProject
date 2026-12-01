# FS07 task traceability

| Workbook activity | Implementation/evidence |
|---|---|
| Day kickoff and objectives | This spec and FS07 setup section in the root README |
| Draw tool-calling loop | `docs/specs/003-fs07-ticket-agent/tool-calling-loop.md` |
| Define tools and complete a tool loop | `backend/app/agent.py`, `/agent/ask`, and five tool-routing scenarios in the scenario data |
| Build and connect an MCP server | `mcp-server/src/index.ts`; test using MCP Inspector with a short-lived bearer token |
| TypeScript MCP SDK and Inspector schema check | `mcp-server/README.md` and Inspector steps |
| Two-tool FastAPI agent and safe writes | `/agent/ask`, pending action endpoints, React approval UI |
| Claude Agent SDK comparison | `docs/specs/003-fs07-ticket-agent/agent-sdk-comparison.md` |
| Ticket Assistant Agent with MCP lab | MCP server, agent endpoint, 8 scenario tests, and permission table in `docs/specs/003-fs07-ticket-agent/permission-table.md` |
| Day 15 knowledge check | Complete and record score in the LMS; no quiz answers are included here |

All live-model criteria remain unverified in mock mode.
