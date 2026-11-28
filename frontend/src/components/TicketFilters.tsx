import type { TicketPriority, TicketStatus } from "../types";

interface Props {
  status: TicketStatus | "";
  priority: TicketPriority | "";
  onStatusChange: (value: TicketStatus | "") => void;
  onPriorityChange: (value: TicketPriority | "") => void;
}

export function TicketFilters({ status, priority, onStatusChange, onPriorityChange }: Props) {
  return (
    <div role="group" className="filters" aria-label="Filter tickets">
      <label>
        <span>Status</span>
        <select value={status} onChange={(event) => onStatusChange(event.target.value as TicketStatus | "")}>
          <option value="">All statuses</option><option value="open">Open</option><option value="in_progress">In progress</option><option value="closed">Closed</option>
        </select>
      </label>
      <label>
        <span>Priority</span>
        <select value={priority} onChange={(event) => onPriorityChange(event.target.value as TicketPriority | "")}>
          <option value="">All priorities</option><option value="low">Low</option><option value="normal">Normal</option><option value="high">High</option><option value="urgent">Urgent</option>
        </select>
      </label>
    </div>
  );
}
