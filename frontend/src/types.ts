export type TicketStatus = "open" | "in_progress" | "closed";
export type TicketPriority = "low" | "normal" | "high" | "urgent";

export interface Ticket {
  id: number;
  title: string;
  description: string;
  status: TicketStatus;
  priority: TicketPriority;
  owner_id: number;
  created_at: string;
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

export interface ProblemDetails {
  title?: string;
  detail?: string;
  status?: number;
}
