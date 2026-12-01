# FS08 Day 16 — Automated Testing and AI-Assisted Refactoring

## Scope and traceability

This change prepares the combined FS02–FS07 project for the FS08 activities in `01 FullStack` rows 146–150. It adds isolated in-memory SQLite integration tests, mocked provider/API tests, three Playwright user flows, and a small behavior-preserving triage refactor.

## Activity 1 — pytest integration tests

`backend/tests/conftest.py` gives each test a fresh in-memory SQLite database shared through `StaticPool`. The suite exercises task and ticket CRUD, authentication/authorization, SLA behavior, FS06 triage, and FS07 agent permissions and approvals. Provider calls in tests are mocked; no live API key or external request is required.

Verified from `backend/`:

```text
python -m pytest -v --cov=app --cov-report=term-missing --cov-report=html --cov-fail-under=80
50 passed
TOTAL 887 statements, 160 missed, 82% displayed (81.96% exact)
Required test coverage of 80% reached.
```

Open `backend/htmlcov/index.html` for the HTML report. This meets the lab's 80% backend coverage target.

## Activity 2 — Playwright end-to-end flows

`frontend/e2e/fs08-ticket-flows.spec.ts` contains three independent synthetic employee flows covering create → update → close, filter an updated ticket then close it, and comment → close. The test creates a fresh synthetic account per flow with an `example.com` address.

Verified on this machine: all three FS08 flows printed `ok` on each of three repetitions (nine passing flow executions). The same test run also included the existing FS05 scenario. The Playwright process stalled after printing the individual passing cases, so this environment did not provide a final summary or exit code; treat the individual passes as observed, and rerun locally if a clean overall exit status is required. The HTML report is generated at `frontend/playwright-report/index.html` when the reporter completes.

The Playwright config chooses its web port from `E2E_WEB_PORT` (default 59187); the API must allow that exact browser origin. Example from `frontend/` when the API is running on port 8000 and CORS is configured for the selected frontend port:

```powershell
$env:E2E_API_BASE_URL = "http://127.0.0.1:8000"
$env:E2E_WEB_PORT = "59187"
$env:PLAYWRIGHT_BROWSERS_PATH = "$PWD\.playwright-browsers"
npm run test:e2e -- --grep "E2E flow" --repeat-each=3 --workers=1
```

For a temporary test API port, set backend `CORS_ALLOWED_ORIGINS` to `http://127.0.0.1:<the E2E web port>`. Keep the API database disposable. Do not stop another process if a selected port is already occupied; choose a free port instead.

## Activity 3 — AI-assisted safe refactor

The triage fallback logic in `backend/app/ai.py` was separated into private helpers for input normalization, category selection, and priority selection. Provider payload serialization was centralized. Public route/schema behavior is unchanged. Parameterized tests assert all six category and four priority cases, and a provider test verifies PII masking and structured output. This was a code-assistant-supported refactor; it does not claim GitHub Copilot usage.

Verified backend suite above includes these regression tests. The frontend unit suite also passed: `npm test` → 8 passed. `npm run build` completed successfully.

## Activity 4 — cross-functional pairing

The sheet requires a QA-track partner to contribute five exploratory test charters and three Playwright tests, followed by a five-line learning note. Repository code cannot establish another learner's participation. Complete this part with a real partner, record both contributions in a shared artifact or commits, and write the learning note.

Suggested charters: blank required fields; employee cross-user access; API outage/retry; ambiguous ticket search; rejected comment proposal creates no comment. The existing E2E flows can be reviewed or extended by the partner.

## Practical lab

The lab asks for at least 80% backend coverage, three E2E flows, deterministic mocked LLM responses, and an AI-assisted triage refactor with unchanged public behavior. Verified backend coverage is 81.96%; deterministic mock and refactor regression tests pass. The nine repeated browser-flow executions printed passing results, but the runner did not return a final exit summary in this environment. A partner-dependent Activity 4 and clean Playwright process exit still need separate evidence before claiming the entire sheet is complete.

## Environment limitation

Earlier backend runs on this Windows machine were blocked by Application Control when a native dependency DLL was loaded. The current backend test run succeeded. If the restriction recurs, report the run as blocked; do not bypass the policy. This training path requires no live LLM call.
