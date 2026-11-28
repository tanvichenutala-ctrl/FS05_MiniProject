# AI usage and verification log

Use this file to record AI assistance used on FS05. Keep real credentials, tokens, and customer data out of prompts and this log.

| Date | Tool | Prompt/task | Changes accepted or rejected | Human checks performed |
|---|---|---|---|---|
| 2026-11-28 | Codex | Combined the existing FS02 FastAPI and FS03 React projects, prepared the FS05 specification, architecture, traceability tasks, and implementation plan. | Combined the projects under one repository; added repo and folder instructions; clarified weekend and UTC behavior before implementing. | Reviewed the folder map, routes, security, migrations, and original source copy boundaries. |
| 2026-11-28 | Codex | Implement the priority SLA, migration, API summary, authentication-aware React flow, summary cards, and SLA displays. | Added UTC weekday calculator and tests; persisted/backfilled deadlines; added role-scoped summary; used in-memory tokens; kept employee priority update forbidden and agents' priority changes SLA-resetting. | Backend tests (20 pass), fresh/existing DB migration checks, frontend tests (5 pass), TypeScript/Vite build, dependency audits. Reviewed low Bandit B105 finding; retained and documented it as an OAuth bearer-label false positive. |
| 2026-11-28 | Codex | Add an automated Playwright ticket flow and report actual verification status. | Added test for synthetic employee registration/login, ticket create/filter/detail/status/comment. Kept browser test pointed at an external disposable API and isolated Vite port. | Scenario reported pass against a disposable local API (1 test, 4.3 seconds); the Windows runner remained open during teardown and was interrupted, so a clean runner exit is not verified. See `VERIFICATION.md`; Lighthouse was not run. |

## Human review notes

- Confirm the SLA policy against `specs/001-sla-tracking/spec.md`: urgent 4 elapsed hours; high 1 weekday; normal 3 weekdays; low 5 weekdays; weekends skipped; UTC timestamps.
- Review the migration/backfill, priority-change authorization, summary scope, and authentication headers.
- Before submission, run Playwright and Lighthouse locally and capture the actual outputs. Explain at least two design choices during the company review.
