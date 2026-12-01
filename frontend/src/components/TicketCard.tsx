import type { Ticket } from "../types";

interface Props {
  ticket: Ticket;
  onOpen: (id: number) => void;
}

export function TicketCard({ ticket, onOpen }: Props) {
  return (
    <li className="ticket-card">
      <button className="ticket-card__open" type="button" onClick={() => onOpen(ticket.id)} aria-label={`Open ticket ${ticket.title}`}>
        <span className="ticket-card__topline">
          <span className="ticket-id">Ticket #{ticket.id}</span>
          <span className={`badge badge--${ticket.status}`}>{ticket.status.replace("_", " ")}</span>
        </span>
        <span className="ticket-card__title">{ticket.title}</span>
        <span className="ticket-category">{ticket.category}</span>
        <span className="ticket-card__description">{ticket.description}</span>
        <span className="ticket-card__footer">
          <span className={`priority priority--${ticket.priority}`}>{ticket.priority}</span>
          <span className={ticket.is_overdue ? "sla sla--overdue" : "sla"}>{ticket.is_overdue ? "Overdue" : `Due ${new Date(ticket.sla_due_at).toLocaleString()}`}</span>
          <span>Open details <span aria-hidden="true">→</span></span>
        </span>
      </button>
    </li>
  );
}
