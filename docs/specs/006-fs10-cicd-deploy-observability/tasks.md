# FS10 task traceability

| Workbook activity | Project implementation | Evidence to capture |
|---|---|---|
| CI on each PR; lint, tests, build; failing test blocks merge | `.github/workflows/ci.yml` runs ruff, pytest, Vitest, Vite production build, and both Docker image builds | Green PR Actions; optionally demonstrate a deliberately failing test on a temporary branch and show red required check, then revert |
| Multi-stage FastAPI Dockerfile with uv; Compose API + PostgreSQL + web; health; secrets | `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`, `.env.compose.example`, database-aware `/health` | Successful `docker compose up --build`, `/health`, login with synthetic seeded user; never include `.env` in screenshots/commit |
| Structured logs, trace, metrics and AI spend observability | `backend/app/observability.py`, middleware, AI child span, Prometheus config, OTEL Collector config, provisioned Grafana dashboard | Grafana dashboard screenshot; Jaeger trace showing `ai.triage`; sample JSON log; no real API key required for infra, but cost panels need configured live token/rates |
| Lab runbook and reproducible deployment | `docs/specs/006-fs10-cicd-deploy-observability/README.md` | Saved workflow, compose, Dockerfiles and screenshot evidence |
| FS10 lab average >=3.5 | Workbook reviewer rubric | Actual reviewer score and evidence URL in LMS |
| Day 18 knowledge check >=80% | LMS quiz (learner attempts independently) | Actual LMS score; this implementation does not answer or submit the quiz |
