import { useCallback, useEffect, useState } from "react";
import { getTicketSummary, listTickets } from "./api/client";
import { CreateTicketForm } from "./components/CreateTicketForm";
import { AIChatPanel } from "./components/AIChatPanel";
import { TicketAgentPanel } from "./components/TicketAgentPanel";
import { LoginForm } from "./components/LoginForm";
import { TicketCard } from "./components/TicketCard";
import { TicketDetail } from "./components/TicketDetail";
import { TicketFilters } from "./components/TicketFilters";
import type { Ticket, TicketPage, TicketPriority, TicketStatus, TicketSummary, User } from "./types";

export default function App() {
  const [token, setToken] = useState("");
  const [user, setUser] = useState<User | null>(null);
  const [page, setPage] = useState<TicketPage | null>(null);
  const [summary, setSummary] = useState<TicketSummary | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [status, setStatus] = useState<TicketStatus | "">("");
  const [priority, setPriority] = useState<TicketPriority | "">("");
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [refresh, setRefresh] = useState(0);

  const load = useCallback(async (authToken: string, signal?: AbortSignal) => {
    setLoading(true); setError("");
    try {
      const [tickets, counts] = await Promise.all([listTickets(authToken, { status, priority }), getTicketSummary(authToken)]);
      if (!signal?.aborted) { setPage(tickets); setSummary(counts); }
    } catch (err) {
      if (!signal?.aborted) setError(err instanceof Error ? err.message : "Could not load tickets. Check that the API is running.");
    } finally { if (!signal?.aborted) setLoading(false); }
  }, [status, priority]);

  useEffect(() => {
    if (!token) return;
    const controller = new AbortController();
    void load(token, controller.signal);
    return () => controller.abort();
  }, [token, load, refresh]);

  const refreshTickets = () => setRefresh((value) => value + 1);
  const handleStatus = (value: TicketStatus | "") => { setStatus(value); setSelectedId(null); };
  const handlePriority = (value: TicketPriority | "") => { setPriority(value); setSelectedId(null); };

  if (!user || !token) return <><header className="topbar"><a className="brand" href="#main"><span className="brand-mark" aria-hidden="true">S</span><span>Seanergy <strong>Service Desk</strong></span></a></header><LoginForm onAuthenticated={(newToken, currentUser) => { setToken(newToken); setUser(currentUser); }} /></>;

  const ticketCount = page?.total ?? 0;
  return (
    <main className="app-shell">
      <header className="topbar"><a className="brand" href="#main" aria-label="Service desk home"><span className="brand-mark" aria-hidden="true">S</span><span>Seanergy <strong>Service Desk</strong></span></a><div className="user-session"><span>{user.name} · {user.role}</span><button className="button button--quiet" type="button" onClick={() => { setToken(""); setUser(null); setPage(null); setSummary(null); setSelectedId(null); }}>Sign out</button></div></header>
      <section className="hero" id="main"><div className="hero-copy"><p className="eyebrow eyebrow--light">FULL STACK · DAY 12 + 14 + 15</p><h1>Every request, on time.</h1><p>Track service requests, see SLA deadlines, and focus on tickets that need attention.</p></div><div className="hero-orbit" aria-hidden="true"><span>01</span><span>02</span><span>03</span></div></section>
      <div className="content-grid">
        <div className="main-column">
          <section className="summary-grid" aria-label="Ticket summary" aria-live="polite">
            <div className="summary-card"><span>Open</span><strong>{summary?.open ?? "—"}</strong></div><div className="summary-card"><span>In progress</span><strong>{summary?.in_progress ?? "—"}</strong></div><div className="summary-card"><span>Closed</span><strong>{summary?.closed ?? "—"}</strong></div><div className="summary-card summary-card--overdue"><span>Overdue</span><strong>{summary?.overdue ?? "—"}</strong></div>
          </section>
          <CreateTicketForm token={token} ownerId={user.id} onCreated={refreshTickets} />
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
          {selectedId !== null ? <TicketDetail token={token} ticketId={selectedId} canChangePriority={user.role === "agent"} onClose={() => setSelectedId(null)} onChanged={refreshTickets} /> : <section className="panel hint-panel"><p className="eyebrow">SLA policy</p><h2>Clear response targets.</h2><ol><li><span>URGENT</span><p>4 elapsed hours</p></li><li><span>HIGH</span><p>1 business day</p></li><li><span>NORMAL</span><p>3 business days</p></li><li><span>LOW</span><p>5 business days</p></li></ol><p className="hint-foot">Business days skip weekends. Deadlines are stored in UTC.</p></section>}
          <AIChatPanel token={token} />
          <TicketAgentPanel token={token} />
          <div className="rubric-note"><span className="rubric-check" aria-hidden="true">✓</span><p><strong>Signed in as {user.role}</strong><br />Your ticket access is checked by the API.</p></div>
        </aside>
      </div>
      <footer className="footer"><span>React · TypeScript · FastAPI · SLA tracking · AI triage · MCP ticket tools</span></footer>
    </main>
  );
}
