import { useState, type FormEvent } from "react";
import { createTicket } from "../api/client";
import type { TicketPriority } from "../types";

interface Props {
  onCreated: () => void;
}

export function CreateTicketForm({ onCreated }: Props) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState<TicketPriority>("normal");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const cleanTitle = title.trim();
    const cleanDescription = description.trim();
    if (!cleanTitle || !cleanDescription) {
      setError("Enter a title and description before creating the ticket.");
      return;
    }
    setError("");
    setSaving(true);
    try {
      const ownerId = Number(import.meta.env.VITE_TRAINING_OWNER_ID || 1);
      await createTicket({ title: cleanTitle, description: cleanDescription, priority, owner_id: ownerId });
      setTitle(""); setDescription(""); setPriority("normal");
      onCreated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create the ticket.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="panel create-panel" aria-labelledby="create-title">
      <div className="section-heading"><div><p className="eyebrow">New request</p><h2 id="create-title">Create a ticket</h2></div><span className="step-number">01</span></div>
      <form onSubmit={submit} noValidate>
        <label htmlFor="ticket-title">Title <span className="required">Required</span></label>
        <input id="ticket-title" value={title} onChange={(event) => setTitle(event.target.value)} maxLength={180} required aria-describedby={error ? "create-error" : undefined} />
        <label htmlFor="ticket-description">Description <span className="required">Required</span></label>
        <textarea id="ticket-description" value={description} onChange={(event) => setDescription(event.target.value)} rows={4} required aria-describedby={error ? "create-error" : undefined} />
        <label htmlFor="ticket-priority">Priority</label>
        <select id="ticket-priority" value={priority} onChange={(event) => setPriority(event.target.value as TicketPriority)}>
          <option value="low">Low</option><option value="normal">Normal</option><option value="high">High</option><option value="urgent">Urgent</option>
        </select>
        {error && <p className="form-error" id="create-error" role="alert">{error}</p>}
        <button className="button button--primary" type="submit" disabled={saving}>{saving ? "Creating…" : "Create ticket"}</button>
      </form>
    </section>
  );
}
