# Architecture and repository map

## Components

```text
Browser (React + TypeScript, Vite :5173)
  ├─ in-memory bearer token ──> FastAPI :8000
  ├─ ticket queue, details, comments, SLA badges
  └─ summary cards: Open, In progress, Closed, Overdue

FastAPI
  ├─ app/main.py: routes, auth dependencies, ownership checks
  ├─ app/ai.py: mock/OpenAI/Anthropic triage, PII masks, fallback and streaming
  ├─ prompts/: versioned triage and assistant prompts
  ├─ app/security.py: Argon2 password hashing and JWT validation
  ├─ app/sla.py: UTC due-date calculation and overdue predicate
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
- CORS allows the local Vite development origin on port 5173 and the isolated Playwright origin on port 59187.

## Useful architecture questions
1. Where are passwords and JWTs handled? `backend/app/security.py`; route dependencies are in `backend/app/main.py`.
2. Where are ticket ownership and roles enforced? Ticket routes and `authorized_ticket` in `backend/app/main.py`.
3. Where does the frontend call the API? `frontend/src/api/client.ts`; UI state and rendering are in `frontend/src/App.tsx` and `frontend/src/components/`.
