# FS06: LLM API Integration and AI Triage

## Goal

Add optional AI-assisted classification and reply drafting to the existing FastAPI and React ticket application. The feature must remain usable in local mock mode without an API account or key.

## Evaluation targets from the training workbook

- Pydantic-validated structured output with at least 95% valid outputs.
- At least 80% category accuracy across 20 synthetic tickets.
- Graceful timeout, rate-limit, provider-error, and no-key fallback to manual triage.
- Mask email addresses and phone-number patterns before any provider call.
- Let the user accept or edit category, priority, and reply; record the decision.
- Record provider/model, prompt version, schema validity, latency, token usage, fallback state, and final selection without persisting raw ticket input.
- Day 14 lab average at least 3.5/5; knowledge check at least 80% (learner completes the scored quiz).

## Scope and design

- The backend uses the official OpenAI Python SDK Responses API or Anthropic Python SDK Messages API when configured. Provider keys are read only by the backend from environment variables or the ignored `backend/.env` file.
- `AI_PROVIDER=mock` is the default. It calls no external service and is for UI and local workflow practice only; mock measurements do not count as a live-provider rubric result.
- The `/ai/triage` route is authenticated and accepts a title and description. Email and phone patterns are masked before the provider receives them. Output is validated against a Pydantic model and retried once for timeout, connection, server, or rate-limit failures. Persistent errors return a clearly labelled deterministic fallback.
- The frontend displays category, priority, and a suggested reply draft. The user can edit all fields before ticket creation. The backend records accepted/overridden outcome against the created ticket.
- `/ai/chat/stream` is an authenticated FastAPI server-sent-event endpoint. The provider path uses async SDK streaming; a synchronous SDK streaming example is available for the terminal lesson. The Vite React app consumes the FastAPI stream directly, so it does not require Next.js or the Vercel AI SDK.
- Ticket category is an additive API/database field with `other` as the migration default; existing ticket URLs and request behavior remain available.

## Security and data handling

- Never send keys from the browser. Never commit `.env` or paste keys into chat, issue text, or screenshots.
- Do not log raw ticket titles/descriptions or provider exceptions. Audit rows contain only the structured result, provider metadata, usage, latency, fallback state, and reviewer decision.
- Mask email and phone patterns before provider calls. This does not identify every form of personal data; use synthetic tickets for training and follow company data policy.
- Ticket and AI routes use the existing bearer authentication. AI decision rows are writable only by the user who created them, and ticket ownership is checked server-side.
- The user remains responsible for reviewing output; no AI reply is automatically sent as a customer comment.

## Verification

- Backend: `python -m pytest -q`; `python -m alembic upgrade head` against a disposable database.
- Frontend: `npm test` and `npm run build`.
- Evaluation: `python -m scripts.evaluate_triage`. Preserve the generated CSV as local evidence; do not commit it. Record whether each row used live or mock/fallback mode.
- Live-provider evidence requires an approved provider key and a successful 20-case evaluation. A mock run cannot demonstrate provider accuracy or live token usage.
