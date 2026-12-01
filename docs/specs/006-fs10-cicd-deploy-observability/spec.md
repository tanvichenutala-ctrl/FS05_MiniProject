# FS10 Day 18 — CI/CD, deployment, and observability

## Acceptance criteria

- A GitHub Actions workflow runs backend lint/tests, frontend tests/build, and Docker image builds for pull requests. A failing job blocks required checks when branch protection is configured.
- The FastAPI and React apps have multi-stage Dockerfiles; Compose starts API, PostgreSQL, and web. Compose also starts Prometheus, Grafana, OpenTelemetry Collector, and Jaeger for the local observability lab.
- API startup applies migrations and seeds only fictional users with password hashes, using local environment values for demo credentials.
- `/health` returns healthy only when the database can answer `SELECT 1`; `/metrics` exposes Prometheus counters/histograms.
- Request logs are JSON with method, route template, status, and duration; no credentials, request bodies, or query strings are logged.
- OpenTelemetry exports HTTP spans and a child `ai.triage` span with provider/model/token count/latency attributes when OTLP is configured. Raw prompts and ticket content are not span attributes.
- Grafana provisions a dashboard with request rate, error rate, API p95, daily AI token use, estimated cost per day, and unpriced provider call count.
- No provider price is guessed. Live provider cost is calculated only when operator-supplied per-million input/output rates are set. Otherwise calls are reported as unpriced. Mock calls are not presented as paid provider usage.
- Secrets are passed through a local ignored `.env` or a deployment secret store; no secret is committed or baked into a frontend image.

## Local limits

The local workstation used for this implementation does not have Docker installed, so the compose stack and image builds have not been executed here. This repo provides configuration and commands, but a working Docker/Compose installation is required for runtime evidence. Cloud deployment/custom domain, hosted Grafana, and LMS scoring remain learner/reviewer tasks.
