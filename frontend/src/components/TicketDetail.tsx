import { useEffect, useState, type FormEvent } from "react";
import { createComment, getTicket, listComments, updateTicketStatus } from "../api/client";
import type { Ticket, TicketComment, TicketStatus } from "../types";

interface Props { ticketId: number; onClose: () => void; onChanged: () => void; }

export function TicketDetail({ ticketId, onClose, onChanged }: Props) {
  const [ticket, setTicket] = useState<Ticket | null>(null);
  const [comments, setComments] = useState<TicketComment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [comment, setComment] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true); setError("");
    Promise.all([getTicket(ticketId), listComments(ticketId)])
      .then(([data, entries]) => { if (active) { setTicket(data); setComments(entries); } })
      .catch((err: unknown) => { if (active) setError(err instanceof Error ? err.message : "Could not load ticket details."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [ticketId]);

  async function changeStatus(value: TicketStatus) {
    try { const updated = await updateTicketStatus(ticketId, value); setTicket(updated); onChanged(); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not update status."); }
  }

  async function submitComment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = comment.trim();
    if (!text) { setError("Write a comment before submitting."); return; }
    try { const added = await createComment(ticketId, text); setComments((current) => [...current, added]); setComment(""); setError(""); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not add comment."); }
  }

  return (
    <section className="panel detail-panel" aria-labelledby="detail-title">
      <div className="section-heading"><div><p className="eyebrow">Ticket detail</p><h2 id="detail-title">{ticket ? `Ticket #${ticket.id}` : "Ticket"}</h2></div><button className="button button--quiet" type="button" onClick={onClose}>Close detail</button></div>
      {loading && <p role="status">Loading ticket details…</p>}
      {!loading && error && !ticket && <p className="error-state" role="alert">{error}</p>}
      {!loading && ticket && <>
        <h3 className="detail-title">{ticket.title}</h3><p>{ticket.description}</p>
        <div className="detail-meta"><span className={`badge badge--${ticket.status}`}>{ticket.status.replace("_", " ")}</span><span className={`priority priority--${ticket.priority}`}>{ticket.priority} priority</span><span>Owner #{ticket.owner_id}</span></div>
        <label htmlFor="ticket-status">Update status</label>
        <select id="ticket-status" value={ticket.status} onChange={(event) => changeStatus(event.target.value as TicketStatus)}>
          <option value="open">Open</option><option value="in_progress">In progress</option><option value="closed">Closed</option>
        </select>
        <div className="comments"><h3>Comments <span className="count">{comments.length}</span></h3>
          {comments.length === 0 ? <p className="muted">No comments yet.</p> : <ul className="comment-list">{comments.map((entry) => <li key={entry.id}><p>{entry.body}</p><time dateTime={entry.created_at}>{new Date(entry.created_at).toLocaleString()}</time></li>)}</ul>}
          <form onSubmit={submitComment}><label htmlFor="new-comment">Add a comment</label><textarea id="new-comment" rows={3} value={comment} onChange={(event) => setComment(event.target.value)} required /><button className="button button--secondary" type="submit">Add comment</button></form>
        </div>
        {error && ticket && <p className="form-error" role="alert">{error}</p>}
      </>}
    </section>
  );
}
