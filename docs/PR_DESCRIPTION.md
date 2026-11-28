# FS05 Priority SLA Tracking

## Summary

- Combine the FS02 FastAPI and FS03 React ticket app under one repository while preserving the existing source projects.
- Add UTC priority-based SLA deadlines, weekend-aware weekday durations, overdue state, and a role-scoped ticket summary.
- Add authenticated login to the React UI, summary cards, and ticket due/overdue displays.
- Add a migration/backfill, unit/API tests, frontend tests, and Playwright acceptance coverage.

## SLA policy

- Urgent: 4 elapsed hours.
- High: 1 business day.
- Normal: 3 business days.
- Low: 5 business days.
- Weekend days are skipped for business-day priorities. Deadlines are stored in UTC and retain the UTC time of day. No holiday calendar is included.
- Agent priority changes restart the SLA. Status changes do not.

## Verification

- Backend: 20 pytest tests pass.
- Frontend: 5 Vitest tests pass; TypeScript/Vite production build passes.
- Fresh and existing SQLite copy migrations reach revision `0004_ticket_sla` and existing ticket deadlines are backfilled.
- `npm audit --audit-level=high`: no vulnerabilities.
- `pip-audit`: no known vulnerabilities.
- Bandit reports one Low B105 on `token_type: "bearer"`, the OAuth scheme label; no Medium/High findings. The result is documented and not suppressed.
- Playwright: the full browser scenario reported passed (1 test, 4.3 seconds) against a disposable DB. The managed Windows runner then hung during teardown and was interrupted, so its clean exit was not verified; rerun locally.
- Lighthouse: not run; capture the score in the review evidence before submission.

## Reviewer walkthrough

1. Inspect `docs/specs/001-sla-tracking/spec.md` for approved SLA edge cases.
2. Review `backend/app/sla.py`, migration `0004_ticket_sla`, and the role-scoped summary route.
3. Review the login token flow in `frontend/src/api/client.ts`, dashboard cards, and ticket detail priority update.
4. Run backend/frontend tests, then execute the disposable-database Playwright flow from the root README.

## AI usage

See `docs/AI_USAGE.md`. Code, migrations, tests, scanner output, and test limitations were reviewed and recorded. Capture the Playwright runner's clean completion and Lighthouse results on the learner's local machine before final acceptance.
