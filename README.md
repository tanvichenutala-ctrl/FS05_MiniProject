# Seanergy Full Stack Training Project (FS02–FS09)

This repository combines the prior FS02 FastAPI backend and FS03 React frontend, adds FS05 priority-based SLA tracking, FS06 optional AI triage/streaming, FS07 ticket tools and MCP, FS08 test/refactor exercises, and FS09 debugging/performance work with similar resolved-ticket suggestions. The source folders on Desktop were left untouched. Use fictional data only.

## Repository map

- `backend/` — FastAPI, authenticated ticket API, UTC SLA logic, optional OpenAI/Anthropic adapters, prompts, migrations, synthetic evaluation cases and tests.
- `frontend/` — React + TypeScript UI, ticket triage controls, a streaming assistant, Vitest tests, and Playwright acceptance test.
- `mcp-server/` — official TypeScript MCP server exposing authenticated ticket search/detail and approval-gated comment proposals.
- `docs/specs/001-sla-tracking/` and `docs/specs/002-fs06-ai-triage/` — feature specifications, implementation plans, and traceability tasks.
- `docs/specs/003-fs07-ticket-agent/` — FS07 spec, implementation plan, task mapping, safety design, and activity artifacts.
- `docs/specs/005-fs09-debug-performance/` — FS09 spec, plan, task traceability, debugging guide, query evaluation, and demo evidence checklist.
- `docs/architecture.md`, `docs/AI_USAGE.md`, `docs/VERIFICATION.md`, `docs/PR_DESCRIPTION.md` — project map and review evidence.

## Local setup (PowerShell)

Open two PowerShell terminals in this repository. Python dependencies should be installed in `backend\.venv`; Node dependencies in `frontend\node_modules`.

### Terminal 1: start an isolated backend

```powershell
Set-Location .\backend
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
$env:DATABASE_URL = "sqlite:///./fs05.db"
$env:JWT_SECRET_KEY = (& .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))")
python -m alembic upgrade head
$env:TRAINING_EMPLOYEE_PASSWORD = [System.Net.NetworkCredential]::new("", (Read-Host "Temporary employee demo password (12+ characters)" -AsSecureString)).Password
$env:TRAINING_AGENT_PASSWORD = [System.Net.NetworkCredential]::new("", (Read-Host "Temporary agent demo password (12+ characters)" -AsSecureString)).Password
python seed.py
Remove-Item Env:TRAINING_EMPLOYEE_PASSWORD
Remove-Item Env:TRAINING_AGENT_PASSWORD
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Before running `seed.py`, set `TRAINING_EMPLOYEE_PASSWORD` and `TRAINING_AGENT_PASSWORD` to temporary synthetic passwords (12+ characters), as described in [backend/README.md](backend/README.md). The seeder hashes them; it never stores plaintext passwords. Keep `JWT_SECRET_KEY` in this terminal for the server's lifetime. It is randomly generated and must not be committed. Open <http://127.0.0.1:8000/docs> to inspect the API.

### Terminal 2: run the frontend

```powershell
Set-Location .\frontend
npm ci
npm run dev
```

Open <http://127.0.0.1:5173>. Sign in with the seeded employee or agent account and the temporary password from terminal 1. The access token remains in memory and is cleared on page reload or sign out. FS06 uses mock mode by default and works without a provider account or API key.

### Enable live FS06 provider calls later

Copy `backend\.env.example` to `backend\.env` and set `AI_PROVIDER` to `openai` or `anthropic`, with the matching API key and model name supplied by the provider. The backend reads this ignored local file; React never receives the key. Keep using `AI_PROVIDER=mock` when you have no key. ChatGPT subscription access does not itself provide API usage. Use synthetic data and check provider terms before sending training examples.

After installing backend requirements, apply migration `0005_fs06_ai_triage` with `python -m alembic upgrade head`. In `/docs`, use `POST /ai/triage`, `POST /ai/triage/{suggestion_id}/decision`, and `POST /ai/chat/stream` after authenticating. The UI shows when a result is mock, fallback, or live and lets you edit the suggested fields before creating a ticket.

## Verify the implementation

Backend, from `backend/` with the virtual environment active:

```powershell
python -m pytest -q
python -m bandit -r app migrations seed.py -x tests
python -m pip_audit
```

Frontend, from `frontend/`:

```powershell
npm test
npm run build
npm audit --audit-level=high
```

### Playwright end-to-end flow

The browser test registers a synthetic employee, signs in, creates a ticket, filters the queue, opens detail, changes status, and adds a synthetic comment. It expects the API to be running with a migrated, **disposable** database and signing secret. Keep the backend running in Terminal 1. In a third terminal:

```powershell
Set-Location .\frontend
npm ci
npx playwright install chromium
$env:E2E_API_BASE_URL = "http://127.0.0.1:8000"
npm run test:e2e
```

Playwright starts its own Vite server on port 59187; it does not manage or modify the database or backend server. Use a disposable database for this test because it creates a synthetic account and ticket. The default E2E API address is `http://127.0.0.1:8000`; override `E2E_API_BASE_URL` if yours differs. If Windows Application Control blocks Python, native modules, or a browser binary, use an IT-approved environment and record that the check could not run; do not bypass the policy.

See [docs/VERIFICATION.md](docs/VERIFICATION.md) for the commands run here and actual results. See [docs/specs/001-sla-tracking/spec.md](docs/specs/001-sla-tracking/spec.md) for accepted SLA behavior and the company evaluation targets.

For FS06 setup, evaluation cases, evidence limits, and provider-key handling, see [docs/specs/002-fs06-ai-triage/spec.md](docs/specs/002-fs06-ai-triage/spec.md). Run the 20-case synthetic evaluation from `backend/` with `python -m scripts.evaluate_triage`; its CSV is ignored by Git. A mock or fallback report is useful for practice, but is not live-provider accuracy evidence.

### FS07 ticket agent and MCP

FS07 defaults to a deterministic mock agent and requires no LLM API key. Apply all schema migrations with `python -m alembic upgrade head`, start FastAPI and the React frontend, then use the Ticket assistant panel to ask about a synthetic ticket. The app logs tool calls and enforces employee/agent access on the server. Comment proposals remain pending until the signed-in user explicitly approves them. A ticket description is treated as untrusted text and cannot approve or trigger a write.

The standalone TypeScript MCP server lives in `mcp-server/`. Install it with `npm install` from that folder and use the instructions in `mcp-server/README.md` to connect MCP Inspector with a short-lived local bearer token. The server exposes `search_tickets` and `get_ticket` as read-only tools; `add_comment` only creates a pending proposal. It has no approval tool.

The mock agent demonstrates tool routing and safety without a provider key. It does not prove live model tool selection or satisfy the workbook's OpenAI/Claude Agent SDK activity. See `docs/specs/003-fs07-ticket-agent/spec.md` for acceptance criteria and limitations.

## FS09 debugging, async routes, and knowledge-base search

The `/tasks`, `/auth/*`, `/users`, and `/ai/*` endpoints are organized into `backend/app/routers/` and use async SQLAlchemy sessions. Existing ticket and agent routes retain their URLs and sync DB implementation. In ticket detail, the similar resolved-tickets panel calls `POST /ai/similar-tickets/{ticket_id}`; the API checks authentication and ticket ownership and returns up to three scored synthetic examples. Mock embeddings with persistent SQLite vectors are the no-key default. Gemini embeddings are optional. Chroma support is optional and not verified on the current Python 3.15 runtime because its `onnxruntime` dependency is unavailable for that Python version.

From `backend/`, run `python -m scripts.evaluate_fs09_similarity` to create a ten-query CSV shortlist, then manually judge each result; the automated expected-ID match does not replace human relevance scoring. Run `python -m scripts.profile_fs09_similarity` for a cold-index vs warm p95 report. The verified mock run recorded 32.52 ms for the first request/index build and warm p95 37.20 ms (<1,500 ms target). Exact local values vary. Follow `docs/specs/005-fs09-debug-performance/README.md` to capture the browser/Python debugger evidence and prepare the five-minute demo. Interactive debugger screenshots, manual relevance scores, PR review, and LMS score must be completed by the learner/reviewer.

## FS10 CI, containers, and observability

FS10 adds `.github/workflows/ci.yml`, multi-stage backend/frontend Dockerfiles, and a Compose stack with PostgreSQL, API, web, Prometheus, Grafana, OpenTelemetry Collector, and Jaeger. The API exposes database-aware `/health` and Prometheus `/metrics`, emits JSON request logs, and traces AI triage without recording prompts or ticket text. Cost metrics use only explicitly configured rates. See `docs/specs/006-fs10-cicd-deploy-observability/README.md` for PowerShell setup, local secret handling, startup/restart/log commands, screenshots, and the lab write-up. Docker was not installed here, so Compose and image runtime evidence must be captured on a machine with Docker Desktop.

## FS08 automated tests and safe refactor

The FS08 Day 16 work is tracked in `docs/specs/004-fs08-testing/`. Verified here: 50 backend tests passed at 81.96% coverage; 8 frontend tests passed and the production build succeeded. The three Playwright flows each printed a pass across three repetitions, though the local runner did not return its final summary. Complete the cross-functional pairing activity with a QA-track partner. See the FS08 guide for commands and evidence limitations.

