# FS02 Backend API Training Project

This project is a local, synthetic-data practice implementation for the Full Stack FS02 curriculum. It combines the Day 10 `/tasks` CRUD exercises and the final persistent ticket API lab so you can practice the same concepts in one repository. Review and understand the code; it is not a substitute for completing or explaining the assessment yourself.

## Requirements

- Python 3.11 or newer
- PowerShell on Windows (commands below are for PowerShell)
- Internet access once to install Python packages

## Setup in PowerShell

From this project folder:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

If PowerShell blocks activation, either use `Set-ExecutionPolicy -Scope Process Bypass` for the current terminal only, or call `.\.venv\Scripts\python.exe` directly in the commands below.

## If Windows blocks SQLAlchemy's native extension

Some managed Windows devices block third-party compiled `.pyd` extensions. If Alembic fails while importing a SQLAlchemy module such as `_util_cy`, reinstall SQLAlchemy from source with its optional C extensions disabled. Run this in the activated project virtual environment:

```powershell
$env:DISABLE_SQLALCHEMY_CEXT = "1"
python -m pip install --force-reinstall --no-deps --no-binary=SQLAlchemy --no-cache-dir "SQLAlchemy>=2.0,<3.0"
Remove-Item Env:DISABLE_SQLALCHEMY_CEXT
python -c "import sqlalchemy; print(sqlalchemy.__version__)"
```

Then retry `python -m alembic upgrade head`. SQLAlchemy documents this build option for compatibility situations. It disables an optional performance extension; it does not disable Windows policy. If Windows blocks another native package or Python itself, use an IT-approved environment rather than changing device controls.

## Create the database and synthetic sample rows

```powershell
$env:DATABASE_URL = "sqlite:///./fs02.db"
python -m alembic upgrade head
python seed.py
python -m alembic current
```

The migration history starts with the task table and adds `due_date`, users, and tickets/comments in the second revision; the third revision adds authentication; the fourth adds and backfills UTC SLA deadlines. The seed script is repeatable and uses synthetic values only.

## FS04 authentication lab

The FS04 revision adds employee/agent authentication to ticket routes. Existing FS02 user rows remain in the database with a null password hash and cannot log in until explicitly provisioned. Registration at `POST /users` now requires a password of at least 12 characters and always creates an employee; clients cannot self-assign the agent role. `GET /users/{user_id}` requires login and allows an employee to read only their own profile; agents can read any profile.

Set a per-session signing secret and temporary synthetic demo passwords in PowerShell. Do this in the same terminal where you will run the seed and API. The passwords are read without echo and are hashed by the seed script; they are not saved in this repository.

```powershell
$env:JWT_SECRET_KEY = (& .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))")
$env:TRAINING_EMPLOYEE_PASSWORD = [System.Net.NetworkCredential]::new("", (Read-Host "Temporary employee demo password (12+ characters)" -AsSecureString)).Password
$env:TRAINING_AGENT_PASSWORD = [System.Net.NetworkCredential]::new("", (Read-Host "Temporary agent demo password (12+ characters)" -AsSecureString)).Password
python -m alembic upgrade head
python seed.py
Remove-Item Env:TRAINING_EMPLOYEE_PASSWORD
Remove-Item Env:TRAINING_AGENT_PASSWORD
python -m uvicorn app.main:app --reload
```

Keep `JWT_SECRET_KEY` in that terminal for the server lifetime so tokens can be verified. Open `/docs`, register another synthetic employee at `POST /users` (use a reserved example address such as `new-trainee@example.com`) or use the seeded email `trainee@example.test`, and authenticate at `POST /auth/token` with the email in the `username` field. Click **Authorize** in Swagger and enter the bearer token. The seeded agent email is `agent@example.test`; use the temporary password you set above. Access tokens expire after 20 minutes. The token contains signed claims, not encrypted data; do not share real tokens or paste them into public decoder websites.

### FS04 authorization checks

- Employees see only their own ticket list and may access/update/delete their own tickets and comments.
- Agents can access all tickets and comments.
- Ticket creation and replacement retain the FS02 `owner_id` field. Employees must use their own ID; agents may assign an existing owner's ID.
- Every protected ticket route requires a bearer token. Missing/invalid/expired tokens return 401; an authenticated employee requesting another user's resource returns 403.
- `/tasks` remains the separate FS02 CRUD exercise and is not covered by this ticket authorization lab.

The combined React UI signs in through `/auth/token`, asks `/auth/me` for the current employee/agent profile, and keeps the token in memory. It sends a bearer token with every protected ticket call and clears it on sign-out or reload. The FS05 UI adds SLA deadlines and overdue state, plus a role-scoped ticket summary.

### FS05 SLA tracking

The ticket deadline is assigned at creation and returned as `sla_due_at`; the API calculates `is_overdue` for open/in-progress tickets. Urgent is four elapsed hours; High, Normal, and Low are one, three, and five weekdays, skipping weekends while preserving UTC time of day. An agent changing priority restarts that ticket's SLA. `GET /tickets/summary` returns status and overdue counts for tickets visible to the authenticated user. See `../docs/specs/001-sla-tracking/spec.md` for the complete policy.

## FS06 AI triage and streaming

The AI feature defaults to `AI_PROVIDER=mock`; it works locally without an API account or key and makes no external call in that mode. For live calls, copy `.env.example` to `.env`, choose `openai` or `anthropic`, and enter a provider API key and a model available to your provider account. Keep `.env` private and out of Git. The key is read only by FastAPI and is never sent to React. ChatGPT and provider API usage are separate; see the root README for the local UI flow.

`POST /ai/triage` returns Pydantic-validated category, priority, reply, provider mode, latency, and token usage. Inputs have email and phone patterns masked before the backend calls a provider. Provider errors and missing keys return an explicitly labelled fallback. `POST /ai/triage/{suggestion_id}/decision` records whether the user accepted or edited the suggestion. `/ai/chat/stream` returns server-sent events; `scripts/streaming_demo.py` demonstrates synchronous and asynchronous streaming. No generated reply is automatically posted as a ticket comment.

From this folder, run `python -m scripts.evaluate_triage` for the 20 synthetic examples. It writes a local report under `evaluation/` (ignored by Git). Do not count mock/fallback rows as live provider accuracy evidence. See `../docs/specs/002-fs06-ai-triage/spec.md` and `../docs/specs/002-fs06-ai-triage/tasks.md` for requirements and traceability.

## FS07 ticket tools, mock agent, and MCP

FS07 uses a deterministic local mock agent by default; it makes no model API calls and needs no provider key. Apply migration `0006_fs07_agent_tools` using `python -m alembic upgrade head`. Authenticated endpoints include:

- `POST /agent/ask` — bounded mock agent using `search_tickets` and `get_ticket` (maximum four tool steps).
- `GET /agent/tools/search_tickets?query=...` and `GET /agent/tools/tickets/{ticket_id}` — scoped read tools for MCP.
- `POST /agent/actions` — create a pending comment proposal; does not write a ticket comment.
- `POST /agent/actions/{action_id}/approve` and `/reject` — separate user decision. Only approval creates the comment.
- `GET /agent/tool-logs` — authenticated caller's minimized, PII-masked tool trace.

Employees are restricted to their own tickets and agents may access all tickets. The MCP server does not expose an approval tool. See `../mcp-server/README.md` for TypeScript SDK and MCP Inspector setup, including how to provide a short-lived bearer token without committing it. Eight synthetic scenarios are in `data/fs07_agent_scenarios.json`; backend tests cover visibility, approval, rejection, injection text, and logs.

The mock agent exercises application-level orchestration and permission checks. It does not establish live LLM tool-selection accuracy or demonstrate the OpenAI/Claude Agent SDK activity; those require a configured provider and an implementation using that SDK.

## Run the tests

```powershell
python -m pytest -q
```

Tests use an isolated temporary SQLite database and do not modify your training database.

## Start the API and open its docs

```powershell
python -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/docs> for interactive Swagger UI or <http://127.0.0.1:8000/openapi.json> for the generated OpenAPI JSON. Stop the server with Ctrl+C. The `python -m` form runs each tool through the active virtual environment's Python instead of its generated `.exe` launcher. If Windows still blocks the Python interpreter or a package DLL, follow your organization's software policy; do not disable it.

## Suggested practice sequence

1. In `/docs`, create a task, list tasks, get it by ID, replace it with PUT, partially change it with PATCH, and delete it. Observe 201 for create and 204 for delete.
2. Add a task with an invalid empty title and request a missing ID. Inspect the `application/problem+json` body.
3. Register an employee with a synthetic password, then log in at `/auth/token`. Click **Authorize** and create a ticket using that employee's own `owner_id`.
4. Log in as the seeded agent and inspect employee tickets and comments. Try the employee token against the other employee's ticket and verify a 403 response.
5. Filter by `status` and `priority`; change `limit` and `offset` to see pagination. Try an unknown owner and a duplicate email to see controlled errors.

### Tests and scans for FS04

```powershell
python -m pytest -q
python -m bandit -r app migrations seed.py -x tests
python -m pip_audit
```

Run `npm audit --audit-level=high` from the FS03 frontend folder if you are scanning that separate project. Save actual command output before and after fixes. A tool that is blocked or cannot access its package index has not passed; record the error and ask for an approved environment rather than bypassing Windows Application Control.

See [FS04_THREATS.md](FS04_THREATS.md) for the five-threat list to review and complete with project-specific evidence. Do not mark a mitigation as verified until you have run its test or inspected the relevant code.
5. Review `migrations/versions` and run `python -m alembic history`, `python -m alembic current`, and (only on a disposable database) `python -m alembic downgrade -1` followed by `python -m alembic upgrade head`.

## API summary

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| GET, POST | `/tasks` | List and create tasks |
| GET, PUT, PATCH, DELETE | `/tasks/{task_id}` | Read, replace, partially update, and delete a task |
| POST | `/auth/token` | Authenticate with email/password and receive a short-lived bearer token |
| GET | `/auth/me` | Return the authenticated user's profile |
| POST | `/users` | Register an employee (password is hashed; role cannot be selected) |
| GET | `/users/{user_id}` | Read own profile; agents may read any profile |
| GET, POST | `/tickets` | List own tickets/create own ticket as employee; agents can access all/assign owner |
| GET, PUT, PATCH, DELETE | `/tickets/{ticket_id}` | Access own ticket as employee; agents can access all |
| GET, POST | `/tickets/{ticket_id}/comments` | Access comments only when authorized for the ticket |
| GET | `/tickets/summary` | Counts for visible tickets by status and overdue state |
| POST | `/ai/triage` | Authenticated schema-validated triage suggestion and metrics |
| POST | `/ai/triage/{suggestion_id}/decision` | Record accepted/overridden suggestion for an authorized ticket |
| POST | `/ai/chat/stream` | Authenticated streaming assistant response (SSE) |
| POST | `/ai/similar-tickets/{ticket_id}` | Return up to three scored synthetic resolved-ticket suggestions for an authorized ticket |

Errors use a compact Problem Details response with `type`, `title`, `status`, `detail`, and `instance`. SQL statements are constructed through SQLAlchemy ORM expressions and bound parameters, rather than string concatenation.

## Scope and limitations

- SQLite keeps setup simple. It is suitable for the exercise, not a production deployment recommendation.
- This is a local training implementation, not a production identity system. It does not implement email verification, password reset, logout/token revocation, account lockout/rate limiting, or production secrets management.
- The `/tasks` practice routes remain unauthenticated. Do not expose this training server to an untrusted network.
- Existing FS02 user rows have no password hash after migration and require explicit credential provisioning before login.
- Pydantic email validation is included for new user registrations; use reserved synthetic addresses such as `learner@example.com`. Legacy `.test` seed rows remain readable and can be provisioned by the seed script.
- Run destructive migration experiments only against a disposable local database.

## FS08 Day 16 — automated tests and safe refactoring

The test client uses an isolated in-memory SQLite database for each pytest test. External model requests are mocked so the suite is deterministic and needs no provider key. `pytest-cov` is included for coverage measurement:

```powershell
python -m pytest -v --cov=app --cov-report=term-missing --cov-report=html --cov-fail-under=80
```

The FS08 Playwright file `e2e/fs08-ticket-flows.spec.ts` contains three synthetic employee flows. Run the backend against a disposable migrated database, then run from `frontend/`:

```powershell
$env:E2E_API_BASE_URL = "http://127.0.0.1:8000"
npm run test:e2e -- --grep "E2E flow" --repeat-each=3
```

The verified suite result is 50 passed with 81.96% coverage. See `../docs/specs/004-fs08-testing/README.md` for activity mapping, the Playwright runner caveat, QA pairing requirement, and evidence limits.

## FS09 Day 17 — async route modules and similar ticket search

`app/routers/tasks.py`, `app/routers/auth.py`, and `app/routers/ai.py` use async SQLAlchemy sessions while retaining existing route paths. The unrelated ticket and agent handlers in `app/main.py` remain in place and preserve their contract. The read-only similar-ticket route checks employee ownership or agent role before retrieval. Mock mode with the persistent local SQLite vector index is the default and needs no API key. For optional Gemini embeddings, set `FS09_EMBEDDING_PROVIDER=gemini` and `GEMINI_API_KEY` in the backend environment; the key is never sent to the browser. Chroma support is optional and requires a compatible Python/onnxruntime installation.

From this folder, run `python -m scripts.evaluate_fs09_similarity` to generate the ten-query CSV, then manually judge relevance; expected-ID matching is only an automated shortlist. Run `python -m scripts.profile_fs09_similarity` to compare the first index-building request with 30 warm requests and write `evaluation/fs09_latency.json`. See `../docs/specs/005-fs09-debug-performance/README.md` for Chrome/VS Code debugger steps, screenshots, manual evaluation, and the demo checklist. The verified local profile recorded 32.52 ms for the cold request and warm p95 37.20 ms against the 1,500 ms target; machine and corpus affect timings.

