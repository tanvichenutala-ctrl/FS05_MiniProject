# FS06 implementation plan

1. Add a server-side provider boundary with mock, OpenAI, and Anthropic modes; load keys only from environment configuration.
2. Add versioned prompts, email/phone masking, Pydantic output validation, timeout/retry/fallback handling, and latency/token metadata.
3. Add an additive ticket category column and an AI triage audit table through Alembic.
4. Add authenticated triage, decision-recording, and streaming endpoints while preserving existing ticket routes.
5. Add React triage controls, editable suggestion fields, visible provider/mode/usage labels, and a stream consumer.
6. Add synthetic 20-case evaluation data, focused API/UI tests, setup instructions, and architecture/traceability documentation.
7. Run only checks permitted by the local environment and report any Windows Application Control or dependency limitation exactly.
