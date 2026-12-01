# Verification record

Checks recorded for the current FS05 + FS06 working tree. Results are from the actual local commands; a mock-provider run is not live LLM evidence.

| Check | Result | Notes |
|---|---|---|
| `npm test` (from `frontend/`) | Passed: 7 tests | Includes editable triage and streamed assistant UI flows. |
| `npm run build` (from `frontend/`) | Passed | TypeScript compilation and Vite production build completed. |
| PowerShell `$env:DATABASE_URL = "sqlite:///./fs06_migration_check.db"; python -m alembic upgrade head` (from `backend/`) | Passed on disposable SQLite database | Migration history reached `0005_fs06_ai_triage`; the temporary database was removed afterward. |
| `python -m pytest -q tests/test_sla.py` (from `backend/`) | Passed: 8 tests | One existing Starlette/httpx deprecation warning. |
| `python -m pytest -q` (from `backend/`) | Incomplete | The command produced no test output for over 90 seconds and was interrupted. A direct import check succeeded and registered all 27 routes. Run the suite again in a normal local terminal to collect the result. |
| `python -m scripts.evaluate_triage` with `AI_PROVIDER=mock` | Ran: 20/20 synthetic cases | Output explicitly reports no live-provider category accuracy or structured-output validity. The CSV is under ignored `backend/evaluation/`. Rerun with an approved provider key to collect rubric evidence. |
| `git diff --check` | Passed | Git printed normal Windows line-ending conversion notices; no whitespace errors were reported. |

No live provider calls, API spend, dependency audit, or security scan were performed. Live provider thresholds in `docs/specs/002-fs06-ai-triage/spec.md` remain unverified until an approved key is configured and the evaluation is rerun.
