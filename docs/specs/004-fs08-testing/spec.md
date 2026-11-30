# FS08 Day 16 — Test pyramid and safe refactor

## Goal

Strengthen this ticket app's automated test coverage and demonstrate small, safe AI-assisted refactoring without changing public behavior.

## Scope

- Pytest integration tests use isolated in-memory SQLite and mock external model calls.
- Playwright covers three employee-facing ticket journeys.
- Triage's deterministic fallback rules are factored into private functions and covered by parameterized behavior tests.
- Coverage is measured over the backend app; no modules are excluded to inflate the percentage.

## Acceptance evidence

- Backend coverage report shows at least 80% measured coverage.
- Three E2E flows pass three consecutive repetitions.
- LLM provider behavior is mocked and deterministic in tests.
- Existing API outputs and behavior remain covered after refactoring.
- QA pairing evidence is provided by the learners, not inferred from repository code.
