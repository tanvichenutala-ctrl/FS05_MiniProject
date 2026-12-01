# Architecture and repository map

## Components

```text
Browser (React + TypeScript, Vite :5173)
  ├─ in-memory bearer token ──> FastAPI :8000
  ├─ ticket queue, details, comments, SLA badges
  └─ summary cards: Open, In progress, Closed, Overdue

FastAPI
  ├─ app/main.py: ticket and agent routes, ownership checks, app setup
  ├─ app/routers/{tasks,auth,ai}.py: extracted async route modules
  ├─ app/database.py: sync sessions for legacy ticket/agent routes; async sessions for tasks/auth/AI
  ├─ app/ai.py: mock/OpenAI/Anthropic triage, PII masks, fallback and streaming
  ├─ app/agent.py + app/agent_tools.py: bounded FS07 mock agent and authenticated ticket tools
  ├─ agent_pending_actions + agent_tool_call_logs: approval state and minimized tool trace
  ├─ mcp-server/: official TypeScript MCP server calling authenticated ticket-tool routes
  ├─ prompts/: versioned triage and assistant prompts
  ├─ app/security.py: Argon2 password hashing and JWT validation
  ├─ app/sla.py: UTC due-date calculation and overdue predicate
  ├─ app/vector_store.py: masked mock/Gemini embeddings and SQLite/optional Chroma similarity search
  ├─ app/observability.py: Prometheus HTTP/AI metrics and optional OTLP tracing
  ├─ app/models.py + SQLite: users, tickets, comments, SLA deadline
  ├─ ai_triage_logs: provider/mode, prompt version, usage/latency, fallback and user decision (no raw input)
  └─ Alembic: schema revisions
```

## Repository folders
- `backend/app/` contains FastAPI routes, schemas, models, database configuration, security, and SLA logic.
- `backend/migrations/` contains the Alembic schema history.
- `backend/tests/` contains isolated API and SLA unit tests.
- `frontend/src/api/client.ts` is the browser-to-API boundary.
- `frontend/src/App.tsx` loads the authenticated queue and summary; components render creation, filters, detail, and SLA indicators.
- `frontend/e2e/` contains browser-level acceptance tests.
- `docs/specs/001-sla-tracking/` contains the spec, plan, and traceable tasks.
- `docs/specs/002-fs06-ai-triage/` contains the FS06 AI triage/streaming spec, plan, and traceability tasks.
- `docs/specs/003-fs07-ticket-agent/` contains FS07 acceptance criteria, implementation plan, task mapping, tool loop, permissions, and SDK comparison.
- `mcp-server/` contains the TypeScript MCP stdio server and Inspector instructions.
- `backend/data/fs09_resolved_tickets.json` and `backend/data/fs09_eval_queries.json` contain synthetic FS09 corpus and evaluation queries.
- `backend/scripts/evaluate_fs09_similarity.py` creates the ten-query result CSV; `profile_fs09_similarity.py` measures local warm p95.
- `docs/specs/005-fs09-debug-performance/` contains FS09 acceptance criteria, plan, task mapping, debug steps, and evidence checklist.
- `.github/workflows/ci.yml` runs backend/frontend checks and builds both container images on pull requests.
- `docker-compose.yml` defines PostgreSQL, API, web, Prometheus, Grafana, OpenTelemetry Collector, and Jaeger.
- `observability/` contains Prometheus scraping, OTEL Collector routing, and provisioned Grafana dashboards.
- `docs/specs/006-fs10-cicd-deploy-observability/` contains the FS10 criteria, runbook, and evidence guide.

## Authentication and authorization
- The browser submits email/password to `POST /auth/token` and holds the bearer token in React memory.
- Ticket and summary requests include `Authorization: Bearer ...`.
- `backend/app/main.py` loads the authenticated user from the token and database.
- Employees see only their own tickets; agents see all tickets. Each resource route enforces this on the server.

## SLA behavior
- SLA deadlines are stored as UTC timestamps on tickets.
- `backend/app/sla.py` calculates the initial deadline from priority and recalculates it when an agent changes priority.
- The API returns `sla_due_at` and `is_overdue` for tickets and counts visible tickets through `GET /tickets/summary`.
- Exact durations, weekday behavior, and overdue definition are specified in `docs/specs/001-sla-tracking/spec.md`.
- FS06 provider credentials are read only by the backend from environment variables or ignored `backend/.env`; the frontend never receives API keys. The default provider mode is mock.
- The triage route masks email and phone patterns before a live provider call, validates structured output with Pydantic, then logs provider/model, prompt version, token usage, latency, fallback, and accepted/overridden choice. It does not persist raw ticket text.
- `/ai/chat/stream` streams provider output through FastAPI SSE to the React UI. `backend/scripts/streaming_demo.py` demonstrates sync and async SDK streaming.
- `/agent/ask` runs the local deterministic mock agent, capped at four tool steps. `search_tickets` and `get_ticket` enforce the existing caller's ownership; tool results are treated as untrusted data.
- `POST /agent/actions` only creates a pending comment proposal. A separate authenticated human approval endpoint creates the actual comment; no model/MCP tool can approve it. The MCP `add_comment` tool only proposes.
- Tool-call traces store masked/minimized arguments and a result summary. No raw ticket description is written to the trace.
- CORS allows the local Vite development origin on port 5173 and the isolated Playwright origin on port 59187.
- `/ai/similar-tickets/{ticket_id}` requires authentication and checks ticket ownership before read-only retrieval. The corpus is synthetic; provider keys stay in the backend environment. SQLite/mock is the verified default; optional Chroma needs a Python version with a compatible `onnxruntime` wheel.

## Useful architecture questions
1. Where are passwords and JWTs handled? `backend/app/security.py`; route dependencies are in `backend/app/main.py`.
2. Where are ticket ownership and roles enforced? Ticket routes and `authorized_ticket` in `backend/app/main.py`.
3. Where does the frontend call the API? `frontend/src/api/client.ts`; UI state and rendering are in `frontend/src/App.tsx` and `frontend/src/components/`.

## FS08 automated testing

FS08 adds an in-memory SQLite pytest fixture, deterministic provider mocks, triage fallback tests, and three Playwright flows. The triage fallback refactor keeps the same public API and is covered by category/priority behavior assertions. See `specs/004-fs08-testing/README.md` for the activity checklist and verification commands. Coverage, E2E stability, and partner activity remain claims only after their evidence is captured.
