# Implementation Tasks and Traceability

| Task | Work | Spec criteria | State |
|---|---|---|---|
| T1 | Add project root instructions, scoped backend/frontend instructions, architecture map, spec, plan, and this task list. | Context/AI verification | Done; commit 2 |
| T2 | Implement UTC weekday SLA calculation and unit tests for priorities, weekends, boundaries, and overdue status. | SLA utility, weekend, overdue criteria | Done; covered by 20 backend tests |
| T3 | Add database migration, existing-ticket backfill, ticket response fields, priority-change recalculation, and API tests. | Persisted deadline, ticket API criteria | Done; fresh and existing DB copies migrated through 0004 |
| T4 | Add authenticated role-scoped `GET /tickets/summary` and tests for employee/agent counts. | Summary authorization criteria | Done; backend API tests |
| T5 | Add frontend login, in-memory bearer token, and attach authorization headers to protected API calls. | React auth integration | Done; frontend tests |
| T6 | Add summary cards and due/overdue displays to list/detail without breaking current ticket workflows. | Frontend SLA criteria | Done; five frontend tests and production build pass |
| T7 | Add Playwright end-to-end coverage for login, ticket creation/filtering, detail, status and comment against a disposable API database. | End-to-end acceptance criterion | Test implemented; it reached login/queue but failed because ticket creation remained pending in this managed environment. See `docs/VERIFICATION.md` and rerun locally |
| T8 | Update root/backend/frontend run instructions, AI usage log, verification record, and PR description. | Evidence and demo criteria | Done |
| T9 | Run backend tests, frontend tests/build, migrations, Playwright, and scan/review findings. | All verification criteria | Partial; see `docs/VERIFICATION.md`; Playwright and Lighthouse remain learner-machine checks |

## Review checklist
- Every task maps to at least one acceptance criterion.
- No implementation begins for an unresolved business rule.
- Each commit covers one coherent milestone and has passing relevant checks.
- Record actual failures and limitations; never present unrun checks as passed.
