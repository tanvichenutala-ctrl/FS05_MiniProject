import { useEffect, useState, type FormEvent } from "react";
import { createComment, getSimilarTickets, getTicket, listComments, updateTicketPriority, updateTicketStatus } from "../api/client";
import type { Ticket, TicketComment, TicketStatus } from "../types";

interface Props { token: string; ticketId: number; canChangePriority: boolean; onClose: () => void; onChanged: () => void; }

export function TicketDetail({ token, ticketId, canChangePriority, onClose, onChanged }: Props) {
  const [ticket, setTicket] = useState<Ticket | null>(null);
  const [comments, setComments] = useState<TicketComment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [comment, setComment] = useState("");
  const [similar, setSimilar] = useState<Awaited<ReturnType<typeof getSimilarTickets>> | null>(null);
  const [similarLoading, setSimilarLoading] = useState(true);
  const [similarError, setSimilarError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true); setError("");
    setSimilar(null); setSimilarLoading(true); setSimilarError("");
    Promise.all([getTicket(token, ticketId), listComments(token, ticketId)])
      .then(([data, entries]) => { if (active) { setTicket(data); setComments(entries); } })
      .catch((err: unknown) => { if (active) setError(err instanceof Error ? err.message : "Could not load ticket details."); })
      .finally(() => { if (active) setLoading(false); });
    getSimilarTickets(token, ticketId)
      .then((result) => { if (active) setSimilar(result); })
      .catch((err: unknown) => { if (active) setSimilarError(err instanceof Error ? err.message : "Could not load similar resolved tickets."); })
      .finally(() => { if (active) setSimilarLoading(false); });
    return () => { active = false; };
  }, [token, ticketId]);

  async function changeStatus(value: TicketStatus) {
    try { const updated = await updateTicketStatus(token, ticketId, value); setTicket(updated); onChanged(); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not update status."); }
  }

  async function submitComment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = comment.trim();
    if (!text) { setError("Write a comment before submitting."); return; }
    try { const added = await createComment(token, ticketId, text); setComments((current) => [...current, added]); setComment(""); setError(""); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not add comment."); }
  }

  return (
    <section className="panel detail-panel" aria-labelledby="detail-title">
      <div className="section-heading"><div><p className="eyebrow">Ticket detail</p><h2 id="detail-title">{ticket ? `Ticket #${ticket.id}` : "Ticket"}</h2></div><button className="button button--quiet" type="button" onClick={onClose}>Close detail</button></div>
      {loading && <p role="status">Loading ticket details…</p>}
      {!loading && error && !ticket && <p className="error-state" role="alert">{error}</p>}
      {!loading && ticket && <>
        <h3 className="detail-title">{ticket.title}</h3><p>{ticket.description}</p>
        <div className="detail-meta"><span className={`badge badge--${ticket.status}`}>{ticket.status.replace("_", " ")}</span><span className={`priority priority--${ticket.priority}`}>{ticket.priority} priority</span><span>Category: {ticket.category}</span><span>Owner #{ticket.owner_id}</span><span className={ticket.is_overdue ? "sla sla--overdue" : "sla"} aria-live="polite">{ticket.is_overdue ? "Overdue" : `SLA due ${new Date(ticket.sla_due_at).toLocaleString()}`}</span></div>
        <section className="similar-panel" aria-labelledby="similar-title">
          <div className="section-heading"><div><p className="eyebrow">Knowledge base</p><h3 id="similar-title">Similar resolved tickets</h3></div>{similar && <span className="similar-provider">{similar.embedding_provider} embeddings · {similar.latency_ms} ms</span>}</div>
          {similarLoading && <p role="status">Searching resolved examples…</p>}
          {!similarLoading && similarError && <p className="form-error" role="alert">{similarError}</p>}
          {!similarLoading && similar && similar.items.length === 0 && <p className="muted">No similar resolved examples were found.</p>}
          {!similarLoading && similar && similar.items.length > 0 && <ol className="similar-list">{similar.items.map((item) => <li key={item.id}><div><strong>{item.title}</strong><span className="similar-score">Score {item.score.toFixed(3)}</span></div><p>{item.resolution}</p></li>)}</ol>}
        </section>
        <label htmlFor="ticket-status">Update status</label>
        <select id="ticket-status" value={ticket.status} onChange={(event) => changeStatus(event.target.value as TicketStatus)}>
          <option value="open">Open</option><option value="in_progress">In progress</option><option value="closed">Closed</option>
        </select>
        {canChangePriority && <><label htmlFor="ticket-priority-update">Update priority</label><select id="ticket-priority-update" value={ticket.priority} onChange={async (event) => {
          const priority = event.target.value as Ticket["priority"];
          try {
            const updated = await updateTicketPriority(token, ticketId, priority);
            setTicket(updated); onChanged();
          } catch (err) { setError(err instanceof Error ? err.message : "Could not update priority."); }
        }}><option value="low">Low</option><option value="normal">Normal</option><option value="high">High</option><option value="urgent">Urgent</option></select><p className="muted">Changing priority resets the SLA deadline.</p></>}
        <div className="comments"><h3>Comments <span className="count">{comments.length}</span></h3>
          {comments.length === 0 ? <p className="muted">No comments yet.</p> : <ul className="comment-list">{comments.map((entry) => <li key={entry.id}><p>{entry.body}</p><time dateTime={entry.created_at}>{new Date(entry.created_at).toLocaleString()}</time></li>)}</ul>}
          <form onSubmit={submitComment}><label htmlFor="new-comment">Add a comment</label><textarea id="new-comment" rows={3} value={comment} onChange={(event) => setComment(event.target.value)} required /><button className="button button--secondary" type="submit">Add comment</button></form>
        </div>
        {error && ticket && <p className="form-error" role="alert">{error}</p>}
      </>}
    </section>
  );
}


