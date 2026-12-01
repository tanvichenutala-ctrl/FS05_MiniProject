# Seanergy FS05 SLA Tracking Mini-Project

This repository combines the prior FS02 FastAPI backend and FS03 React frontend, then adds FS05 priority-based SLA tracking. The source folders on Desktop were left untouched. Use fictional data only.

## Repository map

- `backend/` — FastAPI, authenticated ticket API, UTC SLA logic, Alembic migrations, seed data, unit/API tests, and FS04 threat/scanning notes.
- `frontend/` — React + TypeScript UI, Vitest tests, and Playwright acceptance test.
- `docs/specs/001-sla-tracking/` — approved feature specification, implementation plan, and traceability tasks.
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

Open <http://127.0.0.1:5173>. Sign in with the seeded employee or agent account and the temporary password from terminal 1. The access token remains in memory and is cleared on page reload or sign out.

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
