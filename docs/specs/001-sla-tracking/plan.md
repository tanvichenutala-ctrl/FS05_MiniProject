# Implementation Plan: Priority-Based SLA Tracking

1. **Context and baseline** — keep FS02 and FS03 under one Git root; document commands, auth flow, data ownership, and module boundaries.
2. **Backend domain** — add a pure UTC SLA calculator, persist `sla_due_at`, expose `is_overdue`, add the authenticated summary endpoint, and recalculate the deadline on agent priority changes.
3. **Database migration** — add the deadline column and backfill existing tickets using the approved policy; test fresh and pre-FS05 SQLite databases.
4. **Backend verification** — add unit tests for all priorities, weekend and boundary cases, overdue rules, summary scoping, and route behavior.
5. **Frontend auth integration** — add a login form that calls the existing OAuth token endpoint; keep the token in memory and attach it to every protected API call.
6. **Frontend SLA experience** — add summary cards, due date and overdue indicators to ticket cards/detail, and retain existing filters and interactions.
7. **End-to-end verification** — add one Playwright scenario that logs in, creates a ticket, observes its deadline, filters the queue, opens detail, changes status, and adds a comment. Use a disposable local API database; backend unit/API tests cover deterministic overdue cases.
8. **Review and evidence** — run backend tests, frontend tests/build, migration checks, and Playwright; inspect AI-generated changes; update AI-usage log, verification record, README, and PR description.

## Risk controls
- Never copy `.env`, `.db`, `.venv`, `node_modules`, or build outputs into Git.
- Use a separate disposable database for tests and Playwright.
- Keep deadlines in UTC and centralize business-day rules in one tested function.
- Do not rely on frontend visibility for authorization; the API filters rows and enforces role checks.
- A local Git repository can be created here. Publishing a PR will require a configured remote and access to that Git host.
