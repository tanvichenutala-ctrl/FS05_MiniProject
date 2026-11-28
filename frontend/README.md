# FS03 React Ticket Frontend

This is a React 19 + Vite + TypeScript practice frontend for the Seanergy FS03 Day 11 lab. It connects to the FS02 FastAPI ticket endpoints and includes list filters, client-side form validation, ticket details, comments, status updates, loading/empty/error states, and frontend tests.

## Prerequisites

- Node.js 20.19+ or 22.12+ and npm. These are the current Vite 8 minimums.
- The FS02 FastAPI project from `FS02_FastAPI_Project.zip`.
- If this is a managed Windows device and application control blocks Node package binaries, use an IT-approved environment. Do not weaken device security policy.

## Connect it to FS02

In the FS02 backend's `app/main.py`, enable CORS so the local Vite origin may call the API. Add the import:

```python
from fastapi.middleware.cors import CORSMiddleware
```

Immediately after `app = FastAPI(...)`, add:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Content-Type"],
)
```

The frontend calls `GET /tickets`, `POST /tickets`, `GET /tickets/{id}`, `PATCH /tickets/{id}`, `GET /tickets/{id}/comments`, and `POST /tickets/{id}/comments`. Its create form uses `VITE_TRAINING_OWNER_ID` (default `1`), which should match the synthetic user inserted by the FS02 seed script. If the seeded user has a different ID, set it in `.env`.

## Install and run

From this project folder in PowerShell:

```powershell
npm install
Copy-Item .env.example .env
npm run dev
```

Keep the FS02 API running in a second terminal. Open <http://127.0.0.1:5173>. If the API uses another address, update `VITE_API_BASE_URL` in `.env`, then restart Vite.

## Verify

```powershell
npm test
npm run build
```

Tests cover loading, empty, API-error and required-field validation behavior. Build success checks TypeScript and creates `dist/`.

## Browser practice checklist

1. Create a ticket with a fictional title/description and select a priority.
2. Filter by status and priority; select a combination with no matches to see the empty state.
3. Open a ticket; change status, add a fictional comment, and confirm it appears.
4. Stop the FS02 API and refresh to see the API-down error and retry action. Restart the API and retry.
5. Try submitting the empty form to confirm client validation. Try invalid data directly in Swagger to confirm the backend also validates.
6. Use keyboard-only navigation (Tab, Shift+Tab, Enter, Space) and confirm visible focus and labels.

## Lighthouse accessibility

In Chromium-based browser DevTools, open Lighthouse, select Accessibility, and run an audit at desktop viewport. Aim for an accessibility score of 90 or higher, as the company lab specifies. Save the report and address any failed checks before taking final screenshots. Scores can vary by browser/tool version, so use the audit from your course environment and retain its generated report.

## AI-generated UI review

Use `CHATGPT_REVIEW_PROMPT.md` by attaching this ZIP to a regular ChatGPT chat. ChatGPT can review the uploaded code but cannot run commands on your computer; run tests, builds and Lighthouse locally. Record at least three real improvements you make and explain each (for example: accessible button names, label associations, keyboard focus, or splitting an oversized component). Keep a short AI-usage log with the prompt, changes accepted/rejected, and checks you ran.

## Scope

This is a learning frontend, not production software. It has no authentication or authorization, and the default owner ID is a training convenience. Use only synthetic information. The backend must be reachable from the browser and configured for the Vite CORS origin.
