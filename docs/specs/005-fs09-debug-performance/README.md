# FS09 activities and evidence guide

Use the root repository at `C:\Users\tanvi\Desktop\FS05_SLA_MiniProject`. Keep all test data fictional. The backend and frontend run in separate terminals.

## 1. Chrome DevTools debugging evidence

1. Start the API and React app using the root README instructions. Sign in and open a ticket detail.
2. In `frontend/src/components/TicketDetail.tsx`, choose a simple display expression used only for a visible suggestion value. Temporarily change it to a wrong value or condition (for example, render a fixed string instead of the suggestion title). Do not change authorization or send real data.
3. In Chrome DevTools **Sources**, open the component source, click the line that computes/renders the value to set a breakpoint, reload, then inspect the paused variable and call stack. Identify the expression causing the wrong display. Do not use `console.log` as the debugging method.
4. Revert the temporary line immediately. Confirm the correct UI is back. Capture `FS09-01-react-breakpoint.png` showing the paused source and variables; capture `FS09-02-fixed-ui.png` after reverting.
5. Open DevTools **Network**, filter Fetch/XHR, click a ticket, and inspect `POST /ai/similar-tickets/{id}`. Check the request status, response JSON, timing, and Initiator. For a controlled network failure, stop/restart the API or temporarily block that request in DevTools; capture the failing request and visible detail-page behavior as `FS09-03-network-debug.png`. Unblock it and verify normal recovery.

There is no intentionally seeded production bug in the backend. Use a controlled local failure such as an API stopped on purpose; do not leave a bug in committed source. The Network tab issue is a distinct HTTP/network diagnosis, not a second React source bug.

## 2. VS Code Python debugger evidence

From the repo, open `backend/` in VS Code. Create a temporary `.vscode/launch.json` (the repository ignores editor settings) with:

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "FS09 FastAPI",
      "type": "debugpy",
      "request": "launch",
      "module": "uvicorn",
      "args": ["app.main:app", "--host", "127.0.0.1", "--port", "8000"],
      "cwd": "${workspaceFolder}",
      "justMyCode": true,
      "env": {
        "DATABASE_URL": "sqlite:///./fs05.db",
        "FS09_EMBEDDING_PROVIDER": "mock",
        "FS09_VECTOR_STORE": "sqlite"
      }
    }
  ]
}
```

Set `JWT_SECRET_KEY` in the VS Code launch environment to a locally generated, temporary value if your `.env` is not loaded. Do not include any API key or secret in screenshots.

1. Set a normal breakpoint in `backend/app/routers/ai.py` inside `similar_resolved_tickets`.
2. Add a **conditional breakpoint** on the request's ticket id (e.g. `ticket_id == 1`, adjusting to the synthetic ID in your database).
3. Add `ticket.title`, `ticket.owner_id`, and `current_user.id` to the Watch pane.
4. Start the debugger and request `/ai/similar-tickets/{id}` from the UI or `/docs`. Step into the ownership check and search invocation.
5. Capture the paused debugger with conditional expression and Watch values as `FS09-04-python-debugger.png`. Stop debug session and remove the temporary launch file if you do not want editor configuration in your project.

## 3. Run and evaluate the knowledge-base search

From `backend/`, with the project's environment active:

```powershell
python -m scripts.evaluate_fs09_similarity
```

This writes `backend/evaluation/fs09_similarity_evaluation.csv` with 10 synthetic queries, the expected relevant ID, the top three returned IDs, and an automated hit indicator. Inspect each row against the three titles/resolutions and enter your own human relevance score (relevant/not relevant or the company's scale) in a copy of the evaluation sheet. Do not describe the automated 10/10 ID match as human relevance validation.

To profile locally, run:

```powershell
python -m scripts.profile_fs09_similarity
```

This creates a disposable synthetic user and ticket. The first request builds the persistent local index; it records that cold first-request time, then measures 30 authenticated requests against the warmed index and writes `backend/evaluation/fs09_latency.json`. Record both cold and warm p95, machine/runtime, and whether p95 is under 1,500 ms. This is an index-cold/index-warm comparison, not a claim that a prior code revision was benchmarked. For a reviewer screenshot, capture the terminal report as `FS09-05-latency.png`.

The verified mock profile on this machine was 32.52 ms for the first cold-index request, then 30 warm requests with median 14.46 ms, p95 37.20 ms, and max 44.97 ms. Local results vary. The script deletes its temporary database after finishing.

## 4. Optional Gemini embeddings or Chroma

Default settings require no key and use deterministic mock embeddings with persistent SQLite vectors. If you later choose Gemini, set `FS09_EMBEDDING_PROVIDER=gemini`, `GEMINI_API_KEY`, and optionally `FS09_EMBEDDING_MODEL=gemini-embedding-001` in the backend process environment. Do not put a key in React or commit it. Live embeddings may change result ranking, so rerun the evaluation and manually rate all ten queries.

The optional Chroma adapter is in `backend/app/vector_store.py`, with requirements in `backend/requirements-chroma.txt`. Current Python is 3.15 and the Chroma dependency chain has no compatible `onnxruntime` distribution here. To exercise it, use an approved compatible Python environment, install both base and optional requirements, then set `FS09_VECTOR_STORE=chroma`. The verified baseline for this repository is SQLite.

## 5. Suggested five-minute demo

1. Describe the problem and show the spec/plan.
2. Sign in and open a synthetic ticket; point out up to three similar resolved records and their scores.
3. In `/docs`, show the authenticated similar-ticket endpoint and its response.
4. Show the ten-query evaluation and explain that you personally reviewed the results.
5. Show the p95 report and the FS09 tests. Mention mock vs live provider mode and the Chroma/Python 3.15 limitation accurately.
6. Be ready to explain why async sessions are used in the extracted routers, how ownership is checked, what a similarity score means in this implementation, and why the local p95 is not a production guarantee.

## Expected evidence checklist

- `FS09-01-react-breakpoint.png`
- `FS09-02-fixed-ui.png`
- `FS09-03-network-debug.png`
- `FS09-04-python-debugger.png`
- `FS09-05-latency.png`
- Ten-row manual relevance evaluation copy
- `backend/evaluation/fs09_latency.json`
- Backend test and frontend test/build command results
- PR link and actual reviewer score/feedback when received
