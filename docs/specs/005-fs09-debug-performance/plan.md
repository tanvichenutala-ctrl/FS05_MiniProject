# FS09 implementation plan

1. Keep the combined FS02–FS08 project and its existing routes intact; extract `/tasks`, authentication/user, and AI endpoints into router modules.
2. Add async SQLAlchemy engine/session support for those routers. Continue using the current sync session where unrelated ticket/agent routes depend on it.
3. Add a local resolved-ticket corpus, masked deterministic mock embeddings, persistent SQLite cosine search, and optional Gemini/Chroma adapters.
4. Add an authenticated, ownership-checked similar-ticket endpoint and render the top three suggestions in ticket detail.
5. Add tests, a ten-query evaluation CSV generator, and a repeatable local p95 benchmark.
6. Record exact verification results and provide manual debug/evaluation evidence instructions. Do not claim manual reviewer evaluation or interactive debugger screenshots until performed.

## Design constraints

- No API key is required for the default mock mode.
- No real customer data is included in the corpus or evaluation queries.
- Keep the recommendation endpoint read-only; it does not create or update tickets.
- Keep vector-store path and selected provider/model outside the browser.
- Existing FS07/FS08 working-tree changes are retained; this feature does not commit or clean the repository.
