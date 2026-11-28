# FS04 scan and verification record

Run date: 2026-11-27  
Environment: project `.venv` on Windows; Python 3.15.0

## Verification performed after the FS04 changes

| Check | Command | Result |
|---|---|---|
| Tests | `python -m pytest -q` | 11 passed; one Starlette deprecation warning about using `httpx` with `starlette.testclient`. |
| Migration on fresh disposable SQLite database | `python -m alembic upgrade head`; `python -m alembic current` | Passed; revision `0003_authentication` is head. Temporary database removed. |
| Upgrade existing database copy | `python -m alembic upgrade head` against a copy of `fs02.db` | Passed; existing rows received role `employee` and remain without a password hash, so they cannot log in until explicitly provisioned. Copy removed. |
| Project database migration | `python -m alembic upgrade head`; `python -m alembic current` | Applied to the project's `fs02.db`; revision `0003_authentication` is head. Data check after migration: 3 existing users, 5 tickets, and 3 users awaiting password provisioning. |
| Seed compatibility on existing database copy | `python -m alembic upgrade head`; `python seed.py` with temporary synthetic environment passwords | Passed; the existing `trainee@example.test` account was provisioned with an Argon2 hash and retained its five owned tickets; the temporary copy was removed. |
| SAST | `python -m bandit -r app migrations seed.py -x tests` | Exit code 1 for one low-severity B105 warning. No medium/high findings. It flags the required OAuth response value `token_type: bearer`; this is a protocol label, not a credential. It is left visible and was not suppressed. |
| Dependency audit | `python -m pip_audit` | No known vulnerabilities found after updating the pytest constraint to `pytest>=9.0.3,<10.0`. pip-audit emitted a cache-directory permission warning; the audit itself completed successfully. |

## Baseline limitation

The source was edited before a completed pre-change scan could be captured, and this directory has no Git metadata or source backup. Therefore this record does not claim to contain “before” scan output. Capture a baseline on a preserved copy of the original project if the evaluator specifically requires before/after scan artifacts; do not invent one.

`npm audit` was not run because this backend project has no `package.json`. Run it from the separate FS03 frontend folder if that frontend is included in your submission.
