# Implementation Tasks and Traceability

| Task | Work | Spec criteria |
|---|---|---|
| T1 | Add project root instructions, scoped backend/frontend instructions, architecture map, spec, plan, and this task list. | Context/AI verification |
| T2 | Implement UTC weekday SLA calculation and unit tests for priorities, weekends, boundaries, and overdue status. | SLA utility, weekend, overdue criteria |
| T3 | Add database migration, existing-ticket backfill, ticket response fields, priority-change recalculation, and API tests. | Persisted deadline, ticket API criteria |
| T4 | Add authenticated role-scoped `GET /tickets/summary` and tests for employee/agent counts. | Summary authorization criteria |
| T5 | Add frontend login, in-memory bearer token, and attach authorization headers to protected API calls. | React auth integration |
| T6 | Add summary cards and due/overdue displays to list/detail without breaking current ticket workflows. | Frontend SLA criteria |
| T7 | Add Playwright end-to-end coverage using a disposable database and deterministic test setup. | End-to-end acceptance criterion |
| T8 | Update root/backend/frontend run instructions, AI usage log, demo checklist, and PR description. | Evidence and demo criteria |
| T9 | Run backend tests, frontend tests/build, migrations, Playwright, and scan/review findings. | All verification criteria |

## Review checklist
- Every task maps to at least one acceptance criterion.
- No implementation begins for an unresolved business rule.
- Each commit covers one coherent milestone and has passing relevant checks.
- Record actual failures and limitations; never present unrun checks as passed.
