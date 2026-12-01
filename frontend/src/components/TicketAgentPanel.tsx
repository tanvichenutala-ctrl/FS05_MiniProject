import { useEffect, useState, type FormEvent } from "react";
import { askTicketAgent, decideAgentAction, listPendingAgentActions, proposeAgentComment } from "../api/client";
import type { AgentPendingAction, AgentTurn } from "../types";

export function TicketAgentPanel({ token }: { token: string }) {
  const [question, setQuestion] = useState("");
  const [turn, setTurn] = useState<AgentTurn | null>(null);
  const [ticketId, setTicketId] = useState("");
  const [comment, setComment] = useState("");
  const [action, setAction] = useState<AgentPendingAction | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    let active = true;
    void listPendingAgentActions(token).then((pending) => {
      if (active && pending.length > 0) setAction((current) => current ?? pending[0]);
    }).catch(() => {
      // The main panel remains usable; the action is fetched again when the user creates a proposal.
    });
    return () => { active = false; };
  }, [token]);

  async function ask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!question.trim() || busy) return;
    setBusy(true); setError(""); setNotice("");
    try { setTurn(await askTicketAgent(token, question.trim())); }
    catch (err) { setError(err instanceof Error ? err.message : "The ticket assistant could not answer. Continue manually."); }
    finally { setBusy(false); }
  }

  async function propose(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const id = Number(ticketId);
    if (!Number.isInteger(id) || id < 1 || !comment.trim() || busy) return;
    setBusy(true); setError(""); setNotice("");
    try {
      setAction(await proposeAgentComment(token, id, comment.trim()));
      setComment("");
      setNotice("Comment proposal created. It has not been posted; review and approve it below.");
    } catch (err) { setError(err instanceof Error ? err.message : "The comment proposal could not be created."); }
    finally { setBusy(false); }
  }

  async function decide(decision: "approve" | "reject") {
    if (!action || action.status !== "pending" || busy) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await decideAgentAction(token, action.id, decision);
      setAction({ ...action, status: result.status, decided_at: new Date().toISOString() });
      setNotice(result.status === "approved" ? "Approved. The comment was posted." : "Rejected. No comment was posted.");
    } catch (err) { setError(err instanceof Error ? err.message : "The approval decision could not be saved."); }
    finally { setBusy(false); }
  }

  return (
    <section className="panel agent-panel" aria-labelledby="ticket-agent-title">
      <p className="eyebrow">FS07 · tools &amp; MCP</p>
      <h2 id="ticket-agent-title">Ticket assistant</h2>
      <p className="muted">Local mock agent · no model API call. Ticket text is treated as untrusted data.</p>
      <form onSubmit={ask}>
        <label htmlFor="agent-question">Ask about your tickets</label>
        <textarea id="agent-question" rows={2} maxLength={1000} value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="What is the status of my laptop ticket?" required />
        <button className="button button--secondary" type="submit" disabled={busy || !question.trim()}>{busy ? "Working…" : "Ask ticket assistant"}</button>
      </form>
      {turn && <div className="agent-answer" aria-live="polite">
        <strong>Answer</strong>
        <p>{turn.answer}</p>
        <p className="muted">Mode: {turn.mode} · Tool steps: {turn.steps}/{turn.max_steps}</p>
        {turn.tool_calls.length > 0 && <details>
          <summary>Tool-call trace ({turn.tool_calls.length})</summary>
          <ol>{turn.tool_calls.map((call) => <li key={call.id}><strong>{call.tool_name}</strong>: {call.result_summary}{call.approval_required ? " · approval required" : ""}</li>)}</ol>
        </details>}
      </div>}
      <form className="agent-comment-form" onSubmit={propose}>
        <h3>Propose a ticket comment</h3>
        <label htmlFor="agent-ticket-id">Ticket number</label>
        <input id="agent-ticket-id" type="number" min="1" step="1" value={ticketId} onChange={(event) => setTicketId(event.target.value)} required />
        <label htmlFor="agent-comment">Comment to review</label>
        <textarea id="agent-comment" rows={2} maxLength={800} value={comment} onChange={(event) => setComment(event.target.value)} required />
        <button className="button button--quiet" type="submit" disabled={busy || !ticketId || !comment.trim()}>Create pending proposal</button>
      </form>
      {action && <div className="agent-pending" aria-live="polite">
        <strong>Ticket #{action.ticket_id} · {action.status}</strong>
        <p>{action.body}</p>
        {action.status === "pending" && <div className="agent-decision-actions">
          <button className="button button--primary" type="button" disabled={busy} onClick={() => void decide("approve")}>Approve and post</button>
          <button className="button button--quiet" type="button" disabled={busy} onClick={() => void decide("reject")}>Reject</button>
        </div>}
      </div>}
      {notice && <p className="agent-notice" role="status">{notice}</p>}
      {error && <p className="form-error" role="alert">{error}</p>}
    </section>
  );
}
