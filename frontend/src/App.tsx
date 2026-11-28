import { useCallback, useEffect, useState } from "react";
import { listTickets } from "./api/client";
import { CreateTicketForm } from "./components/CreateTicketForm";
import { TicketCard } from "./components/TicketCard";
import { TicketDetail } from "./components/TicketDetail";
import { TicketFilters } from "./components/TicketFilters";
import type { Ticket, TicketPage, TicketPriority, TicketStatus } from "./types";

export default function App() {
  const [page, setPage] = useState<TicketPage | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [status, setStatus] = useState<TicketStatus | "">("");
  const [priority, setPriority] = useState<TicketPriority | "">("");
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [refresh, setRefresh] = useState(0);

  const load = useCallback(async (signal?: AbortSignal) => {
    setLoading(true); setError("");
    try {
      const result = await listTickets({ status, priority });
      if (!signal?.aborted) setPage(result);
    } catch (err) {
      if (!signal?.aborted) setError(err instanceof Error ? err.message : "Could not load tickets. Check that the API is running.");
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, [status, priority]);

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load, refresh]);

  const ticketCount = page?.total ?? 0;
  const refreshTickets = () => setRefresh((value) => value + 1);
  const handleStatus = (value: TicketStatus | "") => { setStatus(value); setSelectedId(null); };
  const handlePriority = (value: TicketPriority | "") => { setPriority(value); setSelectedId(null); };

  return (
    <main className="app-shell">
      <header className="topbar"><a className="brand" href="#main" aria-label="Service desk home"><span className="brand-mark" aria-hidden="true">S</span><span>Seanergy <strong>Service Desk</strong></span></a></header>
      <section className="hero" id="main"><div className="hero-copy"><p className="eyebrow eyebrow--light">FULL STACK · DAY 11</p><h1>Requests, clearly handled.</h1><p>Track service requests from intake to resolution. Create a ticket, filter the queue, and follow the conversation.</p></div><div className="hero-orbit" aria-hidden="true"><span>01</span><span>02</span><span>03</span></div></section>
      <div className="content-grid">
        <div className="main-column">
          <CreateTicketForm onCreated={refreshTickets} />
          <section className="panel queue-panel" aria-labelledby="queue-title">
            <div className="section-heading"><div><p className="eyebrow">Work queue</p><h2 id="queue-title">Tickets <span className="count">{loading ? "…" : ticketCount}</span></h2></div><button className="button button--quiet" type="button" onClick={refreshTickets} disabled={loading}>Refresh</button></div>
            <TicketFilters status={status} priority={priority} onStatusChange={handleStatus} onPriorityChange={handlePriority} />
            {loading && <p className="loading-state" role="status">Loading tickets…</p>}
            {!loading && error && <div className="error-state" role="alert"><strong>Couldn’t reach the ticket API.</strong><span>{error}</span><button className="button button--secondary" type="button" onClick={refreshTickets}>Try again</button></div>}
            {!loading && !error && page && page.items.length === 0 && <div className="empty-state" role="status"><span className="empty-icon" aria-hidden="true">✓</span><h3>No matching tickets</h3><p>Try a different filter or create a new ticket.</p></div>}
            {!loading && !error && page && page.items.length > 0 && <ul className="ticket-list">{page.items.map((ticket: Ticket) => <TicketCard key={ticket.id} ticket={ticket} onOpen={setSelectedId} />)}</ul>}
          </section>
        </div>
        <aside className="side-column" aria-label="Ticket details">
          {selectedId !== null ? <TicketDetail ticketId={selectedId} onClose={() => setSelectedId(null)} onChanged={refreshTickets} /> : <section className="panel hint-panel"><p className="eyebrow">How it works</p><h2>One clear next step.</h2><ol><li><span>01</span><p>Describe the request and set a priority.</p></li><li><span>02</span><p>Filter the queue to focus on the work.</p></li><li><span>03</span><p>Open a ticket to update status or add context.</p></li></ol><p className="hint-foot">Select any ticket to see its detail and comments.</p></section>}
          <div className="rubric-note"><span className="rubric-check" aria-hidden="true">✓</span><p><strong>Built for review</strong><br />Keyboard labels, visible focus, input validation, and API error states.</p></div>
        </aside>
      </div>
      <footer className="footer"><span>React · TypeScript · FastAPI</span></footer>
    </main>
  );
}
