# FS10 Day 18 — runbook and evidence

Project folder: `C:\Users\tanvi\Desktop\FS05_SLA_MiniProject`.

## 1. Run CI checks locally

Backend terminal:

```powershell
Set-Location C:\Users\tanvi\Desktop\FS05_SLA_MiniProject\backend
..\.venv\Scripts\Activate.ps1
ruff check app\observability.py app\routers\ai.py
python -m pytest -q
```

Frontend terminal:

```powershell
Set-Location C:\Users\tanvi\Desktop\FS05_SLA_MiniProject\frontend
npm ci
npm test -- --run
npm run build
```

`.github/workflows/ci.yml` runs backend lint/tests, frontend test/build, then builds both images for each PR. To make a failing check block merge, a repository maintainer must also configure branch protection/rulesets and require the CI jobs. Capture a successful Actions run as `FS10-01-github-actions.png`. If showing a failing-test demonstration, use a temporary branch and revert the temporary test change afterward.

## 2. Run the Docker Compose stack

Docker was not installed in the implementation environment, so these commands and screenshots must be verified on a machine with Docker Desktop.

From the repository root:

```powershell
Copy-Item .env.compose.example .env
```

Edit `.env` and replace placeholders for `POSTGRES_PASSWORD`, `JWT_SECRET_KEY` (at least 32 characters), `TRAINING_EMPLOYEE_PASSWORD` and `TRAINING_AGENT_PASSWORD` (both 12+ characters). Use synthetic values only. You may generate URL-safe values with:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Keep `.env` local; it is ignored by Git. Leave `AI_PROVIDER=mock` unless you intentionally configure a provider key. Keep AI token rates blank unless you know the actual provider/model rates.

Start everything:

```powershell
docker compose up --build --wait
```

Compose builds and starts PostgreSQL, API, web, Prometheus, Grafana, OpenTelemetry Collector, and Jaeger. API startup applies migrations and seeds synthetic employee/agent accounts using hashed passwords.

Open the app at `http://localhost:5173`; API docs at `http://localhost:8000/docs`; health at `http://localhost:8000/health`; metrics at `http://localhost:8000/metrics`; Prometheus at `http://localhost:9090`; Grafana at `http://localhost:3000`; Jaeger at `http://localhost:16686`. Demo employee login is `trainee@example.test` with the local `TRAINING_EMPLOYEE_PASSWORD` value.

Check services and logs:

```powershell
docker compose ps
docker compose logs --tail 100 api
docker compose logs --tail 100 db
```

Stop without deleting data: `docker compose down`. To erase the local Compose database and vector data and start over, use `docker compose down -v` only if you accept that data loss.

Capture healthy services as `FS10-02-compose.png` and `/health` returning `{"status":"ok","database":"ok"}` as `FS10-03-health.png`.

## 3. Logs, metrics, traces

Request logs are JSON containing event, method, route template, response status, and duration. They exclude auth headers, query strings, request bodies, passwords, tokens, and ticket content. Show one line from `docker compose logs -f api` as `FS10-04-structured-log.png`.

The provisioned Grafana dashboard **Seanergy API Observability** shows request rate, error rate, p95 latency, AI token usage over 24 hours, estimated cost over 24 hours, and unpriced provider calls. Prometheus queries:

```promql
sum by (route) (rate(ticket_api_requests_total[5m]))
sum by (status) (rate(ticket_api_request_errors_total[5m])) * 60
histogram_quantile(0.95, sum by (le, route) (rate(ticket_api_request_duration_seconds_bucket[5m])))
sum by (provider, model) (increase(ticket_ai_estimated_cost_usd_total[24h]))
sum by (provider, direction) (increase(ticket_ai_tokens_total[24h]))
sum by (provider, model) (increase(ticket_ai_unpriced_calls_total[24h]))
```

Cost estimates use `AI_COST_INPUT_USD_PER_1M` and `AI_COST_OUTPUT_USD_PER_1M`, set to known prices per million tokens. If rates are blank, live calls are counted as unpriced. Mock calls are not displayed as paid usage. Make requests, wait for Prometheus’s 10-second scrape, then capture Grafana as `FS10-05-grafana.png`.

FastAPI instrumentation emits HTTP spans. `/ai/triage` adds a nested `ai.triage` span with provider/mode/model/tokens/latency attributes where available. It omits prompts, ticket title/description, email, and passwords. Submit a synthetic triage request, then in Jaeger select service `seanergy-ticket-api`, find `POST /ai/triage`, expand the child span, and capture `FS10-06-jaeger-trace.png`.

## 4. Cloud deployment and custom domain

The code is container-ready, but a cloud account, registry, DNS domain, provider, and credentials were not supplied, so cloud deployment is not performed. Use a company-approved platform and its secret store; never paste cloud credentials here or commit them. If cloud hosting is out of scope, document “local Compose deployment demonstrated; cloud deployment/custom domain not performed.”

## 5. Paste-ready lab report

> **FS10 implementation:** I added GitHub Actions checks for backend lint/tests, frontend tests/build, and Docker image builds. I added multi-stage Dockerfiles for FastAPI and React and a Compose stack for PostgreSQL, API, web, Prometheus, Grafana, OpenTelemetry Collector, and Jaeger. API startup applies migrations and seeds synthetic users with hashed passwords. Secrets are supplied via a local ignored `.env` or deployment secret store.
>
> **Observability:** API requests are recorded as structured JSON logs and Prometheus metrics for request rate, errors, and duration. HTTP spans and a nested AI triage span are exported over OTLP. Grafana shows latency, errors, tokens, estimated daily cost, and unpriced calls. Costs are estimated only when known model rates are configured.
>
> **Verification:** Backend tests: [actual result]. Frontend tests/build: [actual result]. GitHub Actions: [actual run link/status]. Compose: [actual result or “not run: Docker unavailable”]. Health: [actual result]. Dashboard and trace evidence: [actual result]. Cloud deployment/custom domain: [actual status].
>
> **Evidence:** [insert workflow, Compose, health, structured log, Grafana, and Jaeger screenshots].

Replace every bracketed item with actual results. Reviewer score and quiz score must come from your actual reviewer/LMS; this implementation does not complete the quiz.
