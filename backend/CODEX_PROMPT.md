# Copy this prompt into Codex

Open this extracted project folder in Codex and paste the prompt below. The prompt asks Codex to inspect and run the supplied project, report what it verifies, and ask before making broad or destructive changes.

```text
You are helping me complete the Seanergy FS02 backend API training tasks using this local project.

First inspect README.md, the source, migrations, and tests. Do not replace the existing implementation wholesale. Tell me the commands you intend to run and any environment assumptions. Then:

1. Confirm the Python environment and dependencies. If packages are missing, tell me the exact install command; do not install globally.
2. Run the Alembic migration chain with `python -m alembic` against a fresh local SQLite database and report the final revision and tables. Use the active virtual environment's Python for all tools so blocked generated `.exe` launchers are avoided.
3. Run the supplied pytest suite with `python -m pytest -q`. If a test fails, identify the cause, propose the smallest repair, make the repair, and rerun the affected tests plus the full suite.
4. Start the FastAPI app only if I ask, or give me the exact command `python -m uvicorn app.main:app --reload`. Do not claim a server started unless you observed it.
5. Check the generated OpenAPI schema, CRUD routes, 201/204 status codes, validation behavior, Problem Details responses, SQLAlchemy relationships, status/priority filters, pagination, and comments.
6. Explain any code changes and list what I should manually try in /docs. Keep examples synthetic. Never add real personal data, credentials, or API keys.
7. Do not answer the training knowledge check on my behalf. You can quiz me and explain concepts after I attempt an answer.

Use the project-local virtual environment. Keep changes small and explain them before applying any change that alters the API contract or database schema.
```
