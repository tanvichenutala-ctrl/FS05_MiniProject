# FS06 traceability tasks

| Requirement | Implementation | Verification/evidence |
|---|---|---|
| Secure optional provider setup | `backend/app/config.py`, `backend/app/ai.py`, `backend/.env.example` | No-key mock/fallback tests; keep local keys out of Git |
| OpenAI Responses and Anthropic Messages APIs | `backend/app/ai.py`, `backend/requirements.txt` | Live provider calls require a configured approved key |
| Prompt and structured schema | `backend/prompts/triage_v1.txt`, `backend/app/schemas.py`, `backend/app/models.py` | Provider output validity is recorded and reported by the 20-case evaluator |
| Mask email/phone before calls | `backend/app/ai.py` | `test_mask_pii_replaces_email_and_phone` |
| Human accept/edit and decision log | `backend/app/main.py`, `backend/app/models.py`, `frontend/src/components/CreateTicketForm.tsx` | API/UI decision tests; audit row has no raw input |
| Fallback/error handling | `backend/app/ai.py` | missing-key test; provider timeout/rate-limit handling in provider boundary |
| Async UI stream and sync lesson example | `backend/app/ai.py`, `backend/app/main.py`, `backend/scripts/streaming_demo.py`, `frontend/src/components/AIChatPanel.tsx` | Mock stream and frontend build/test |
| 20 synthetic evaluation cases | `backend/data/fs06_eval_cases.json`, `backend/scripts/evaluate_triage.py` | Local CSV output; live result only counts when all calls use live mode |
| Additive category migration | `backend/migrations/versions/0005_fs06_ai_triage.py`, schemas and frontend types | Alembic on a disposable database; existing ticket tests |
