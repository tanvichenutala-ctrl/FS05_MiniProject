# Repository guidance

## Purpose and safety
- This is a local Seanergy training application combining a FastAPI backend and React frontend.
- Use synthetic identities, tickets, comments, and passwords only. Never commit `.env`, database files, tokens, or real customer data.
- Keep the FS02 `/tasks` exercise behavior separate from the ticket API unless the task explicitly includes it.
- Make small, reviewable changes. For feature work, update the spec/task mapping, implementation, tests, and docs together.

## Architecture
- `backend/` owns persistence, migrations, authentication, authorization, business rules, and API schemas.
- `frontend/` owns React views and calls the API through `src/api/client.ts`; it must not implement security decisions.
- `docs/architecture.md` is the shared repository map. Keep it accurate when routes or data flow change.
- Scoped instructions in `backend/AGENTS.md` and `frontend/AGENTS.md` add directory-specific rules.

## Verification
- Backend: from `backend/`, run `python -m pytest -q`; apply migrations to a disposable/local database with `python -m alembic upgrade head`.
- Frontend: from `frontend/`, run `npm test` and `npm run build`.
- End-to-end: run the documented Playwright command from the repository root.
- Report commands and actual outcomes. Do not claim a check passed if it was skipped or blocked.
- Keep API response changes additive where possible and update backend/frontend types together.

## FS05 specification-first rule
- The accepted SLA policy is defined in `docs/specs/001-sla-tracking/spec.md`.
- Keep implementation tasks traceable to that spec. If behavior conflicts with the spec, update the spec and acceptance tests in the same reviewable change.
