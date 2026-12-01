import { useState, type FormEvent } from "react";
import { createTicket, recordTriageDecision, requestTriage } from "../api/client";
import type { TicketCategory, TicketPriority, TriageResult } from "../types";

interface Props {
  token: string;
  ownerId: number;
  onCreated: () => void;
}

export function CreateTicketForm({ token, ownerId, onCreated }: Props) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState<TicketPriority>("normal");
  const [category, setCategory] = useState<TicketCategory>("other");
  const [triage, setTriage] = useState<TriageResult | null>(null);
  const [replyDraft, setReplyDraft] = useState("");
  const [triageLoading, setTriageLoading] = useState(false);
  const [triageError, setTriageError] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function suggestTriage() {
    if (!title.trim() || !description.trim()) {
      setTriageError("Add a title and description before requesting a suggestion.");
      return;
    }
    setTriageError(""); setTriageLoading(true);
    try {
      const result = await requestTriage(token, { title: title.trim(), description: description.trim() });
      setTriage(result); setCategory(result.suggestion.category); setPriority(result.suggestion.priority);
      setReplyDraft(result.suggestion.suggested_reply);
    } catch (err) {
      setTriageError(err instanceof Error ? err.message : "Could not get a triage suggestion.");
    } finally { setTriageLoading(false); }
  }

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
      const ticket = await createTicket(token, { title: cleanTitle, description: cleanDescription, priority, owner_id: ownerId, category });
      let decisionNotice = "";
      if (triage) {
        try {
          await recordTriageDecision(token, triage.suggestion_id, { ticket_id: ticket.id, category, priority, suggested_reply: replyDraft });
        } catch {
          decisionNotice = " Ticket created, but the AI review decision could not be logged.";
        }
      }
      setTitle(""); setDescription(""); setPriority("normal"); setCategory("other"); setTriage(null); setReplyDraft("");
      if (decisionNotice) setError(decisionNotice.trim());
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
        <button className="button button--secondary" type="button" onClick={suggestTriage} disabled={triageLoading || saving}>{triageLoading ? "Reviewing ticket…" : "Suggest category, priority & reply"}</button>
        {triage && <div className="ai-suggestion" aria-live="polite">
          <p className="eyebrow">AI-assisted suggestion · {triage.mode === "live" ? `${triage.provider} live` : `${triage.mode} mode`}</p>
          {triage.fallback_used && <p className="muted">The provider was unavailable ({triage.fallback_reason ?? "provider error"}), so this is a simple fallback suggestion. Review it manually.</p>}
          {triage.mode === "mock" && <p className="muted">Demo mode: no external API was called. Review and edit all fields.</p>}
          <label htmlFor="ticket-category">Category</label>
          <select id="ticket-category" value={category} onChange={(event) => setCategory(event.target.value as TicketCategory)}>
            <option value="access">Access</option><option value="account">Account</option><option value="hardware">Hardware</option><option value="network">Network</option><option value="software">Software</option><option value="other">Other</option>
          </select>
          <label htmlFor="ticket-reply-draft">Suggested reply draft (edit before using)</label>
          <textarea id="ticket-reply-draft" value={replyDraft} onChange={(event) => setReplyDraft(event.target.value)} rows={3} maxLength={800} />
          <small>Latency: {triage.latency_ms} ms · Tokens: {triage.input_tokens ?? "—"} in / {triage.output_tokens ?? "—"} out · Schema valid: {triage.structured_output_valid === null ? "—" : triage.structured_output_valid ? "yes" : "no"} · Prompt {triage.prompt_version}</small>
        </div>}
        {triageError && <p className="form-error" role="alert">{triageError}</p>}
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
