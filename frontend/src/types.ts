export type TicketStatus = "open" | "in_progress" | "closed";
export type TicketPriority = "low" | "normal" | "high" | "urgent";

export interface User { id: number; name: string; email: string; role: "employee" | "agent"; }

export interface Ticket {
  id: number;
  title: string;
  description: string;
  status: TicketStatus;
  priority: TicketPriority;
  owner_id: number;
  created_at: string;
  sla_due_at: string;
  is_overdue: boolean;
}

export interface TicketPage {
  items: Ticket[];
  total: number;
  limit: number;
  offset: number;
}

export interface TicketComment {
  id: number;
  ticket_id: number;
  body: string;
  created_at: string;
}

export interface TicketSummary { open: number; in_progress: number; closed: number; overdue: number; }

export interface ProblemDetails {
  title?: string;
  detail?: string;
  status?: number;
}
