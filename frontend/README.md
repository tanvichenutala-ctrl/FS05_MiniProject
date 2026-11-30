# FS03/FS05/FS06 React ticket frontend

React 19 + Vite + TypeScript frontend for the combined FS02/FS03/FS05/FS06 repository. The frontend signs in through the FastAPI token endpoint, keeps the bearer token in memory, and sends it with protected requests. It renders role-visible ticket data, SLA deadlines, AI-assisted editable triage, and a streaming assistant panel. AI defaults to mock mode and requires no key for local practice.

## Install and run

From this folder in PowerShell:

```powershell
npm ci
npm run dev
```

Run the FastAPI service from the sibling `backend/` folder; see the repository root README. Open <http://127.0.0.1:5173> and sign in with the synthetic employee or agent account provisioned by `backend/seed.py`. Set `VITE_API_BASE_URL` in `.env` if the API uses a different address. Do not put passwords or tokens in `.env`.

Provider API keys belong only in `backend/.env` and are read by FastAPI. Never put an LLM key in the frontend environment. The UI labels mock/fallback results and requires the user to review or edit a suggestion before ticket creation.

## Checks

```powershell
npm test
npm run build
npm audit --audit-level=high
```

For the full browser flow, keep a migrated FastAPI instance running against a disposable database, then run:

```powershell
npx playwright install chromium
$env:E2E_API_BASE_URL = "http://127.0.0.1:8000"
npm run test:e2e
```

The Playwright scenario creates a synthetic employee, ticket, and comment in the configured API database. It launches a separate Vite process on port 59187. See the root README for exact setup and [../docs/VERIFICATION.md](../docs/VERIFICATION.md) for observed results.
