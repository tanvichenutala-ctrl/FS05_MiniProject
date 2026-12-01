# FS09 Day 17 — Debugging, performance, and knowledge-base search

## Workbook mapping

This feature maps to the FS09 FullStack Day 17 rows in the curriculum workbook: browser and Python debugging, async route/database work, and Mini-Project 2. Use fictional records only.

## User story

As an authenticated ticket user, I want the ticket detail view to suggest up to three relevant resolved-ticket examples, so that I can see prior resolutions while handling a similar issue.

## Acceptance criteria

- `/tasks`, `/auth/*`, `/users`, and `/ai/*` are registered from separate `APIRouter` modules. Existing route paths, request/response schemas, and authentication behavior stay compatible.
- Those routers use SQLAlchemy async sessions. Existing ticket and MCP/agent endpoints keep their existing sync implementation and routes.
- `POST /ai/similar-tickets/{ticket_id}` returns at most three resolved examples with a bounded 0–1 relevance score, embedding provider and measured request latency.
- The route requires a bearer token, verifies the ticket exists, and enforces employee ownership; agents may access any ticket.
- Synthetic resolved-ticket records can be indexed locally without an API key. Optional Gemini embeddings use separate document and query task types. PII masking happens before either provider sees input.
- The detail UI displays result title, resolution, score, provider, and latency. Retrieval failures are shown without breaking the ticket detail/comments view.
- Ten synthetic evaluation queries are provided. Automated expected-ID retrieval is a shortlist check; the learner must judge relevance manually and record the score in the evaluation sheet.
- A local profile script runs at least 20 warm requests and reports p95. Target: p95 < 1,500 ms locally. Measurements are environment-specific and not production performance guarantees.
- Debugging steps produce screenshots for a reversible React bug/breakpoint, DevTools network issue, and a FastAPI conditional breakpoint/watch. Temporary defects are reverted before submission.

## Storage and provider choice

The default local vector index is SQLite with deterministic mock embeddings so the feature runs without an API key. Gemini embeddings are opt-in through `GEMINI_API_KEY` and `FS09_EMBEDDING_PROVIDER=gemini`. An optional Chroma adapter and `requirements-chroma.txt` are included. Chroma is not installed or verified in the current Python 3.15 environment because its `onnxruntime` dependency has no compatible distribution there; the verified route uses SQLite. On a supported Python version, install the optional requirements and set `FS09_VECTOR_STORE=chroma` to exercise Chroma.

## Acceptance commands

From `backend/`:

```powershell
python -m pytest -q
python -m scripts.evaluate_fs09_similarity
python -m scripts.profile_fs09_similarity
```

From `frontend/`:

```powershell
npm test -- --run
npm run build
```

See `plan.md`, `tasks.md`, and `README.md` for implementation sequence, evidence, and manual activities.
