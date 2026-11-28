# FS05 verification record

Recorded on 2026-11-28. Commands were run against this combined checkout. The FS02 and FS03 Desktop source folders were not edited.

## Results

| Check | Result | Notes |
|---|---|---|
| Backend unit/API tests | **Passed: 20 tests** | `python -m pytest -q`; one upstream Starlette/httpx deprecation warning from the installed test-client stack. |
| Fresh and existing database migration | **Passed** | `python -m alembic upgrade head` applied through `0004_ticket_sla` to a fresh DB and a temporary copy of the existing FS02 DB; existing ticket rows received deadlines. Original DB was not modified. |
| Frontend unit tests | **Passed: 5 tests** | `npm test`; login, authenticated queue, loading/error, form validation, due text, comments and bearer header. |
| Production frontend build | **Passed** | `npm run build`; TypeScript and Vite build completed. Bundle: 236.44 kB JS (72.80 kB gzip), 9.41 kB CSS (2.97 kB gzip). |
| Frontend dependency audit | **Passed** | `npm audit --audit-level=high`: 0 vulnerabilities. |
| Python dependency audit | **Passed** | `python -m pip_audit`: no known vulnerabilities. A local cache write warning occurred because this managed environment restricts that cache directory. |
| Bandit | **Finding to review** | One Low/Medium-confidence B105 at the standard OAuth response field `token_type: "bearer"`. It is a protocol value, not a password or secret. No suppression was added; there are no Medium or High findings. |
| Playwright full-stack acceptance | **Failed / needs local rerun** | Test and config are present. In the managed desktop environment, the browser reached sign-in and rendered the queue. The create request wrote a row to the disposable DB, but the browser stayed at “Creating…” and did not receive a response before the assertion timeout. Earlier attempts to run the API in a separate execution session also timed out. No pass is claimed; rerun against the disposable local API using the commands in the root README and inspect browser Network/API logs if it recurs. |
| Lighthouse/accessibility score | **Not measured here** | Lighthouse must be run in the learner's browser; no score is claimed. |

## Important implementation decisions

- SLA deadlines are UTC instants. High/Normal/Low advance by weekdays preserving the UTC time of day; no holidays are modelled. Urgent adds four elapsed hours.
- Agent priority changes restart the SLA; status changes preserve it. Employees cannot change priority through ticket update routes.
- The ticket summary endpoint is role-scoped and ignores list filters.
- Frontend tokens are React state only, so reload requires sign-in again.
- E2E creates synthetic data, so run it against a dedicated disposable database.

## Playwright on the learner's machine

1. Start the backend with a migrated disposable SQLite database and a random `JWT_SECRET_KEY`; use port 8000 or set `E2E_API_BASE_URL`.
2. From `frontend/`, run `npm ci`, `npx playwright install chromium`, and `npm run test:e2e`.
3. The test starts Vite on port 59187 and then registers a synthetic user, creates a ticket, filters, changes status, and adds a comment.
4. If a test fails, inspect `frontend/playwright-report/` and `frontend/test-results/`; do not report an unrun or failed browser check as passed.

## Security finding disposition

Bandit B105 inspects `app/main.py` where `/auth/token` returns `{"access_token": ..., "token_type": "bearer"}`. The literal is the standardized OAuth bearer-token scheme label. The actual JWT secret comes from `JWT_SECRET_KEY`, and no password/token secret is hardcoded in this response. The scanner finding is retained for reviewer visibility rather than suppressing it.
