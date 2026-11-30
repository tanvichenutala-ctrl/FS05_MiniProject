export type TicketStatus = "open" | "in_progress" | "closed";
export type TicketPriority = "low" | "normal" | "high" | "urgent";
export type TicketCategory = "access" | "account" | "hardware" | "network" | "software" | "other";

export interface User { id: number; name: string; email: string; role: "employee" | "agent"; }

export interface Ticket {
  id: number;
  title: string;
  description: string;
  status: TicketStatus;
  category: TicketCategory;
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

export interface TriageSuggestion { category: TicketCategory; priority: TicketPriority; suggested_reply: string; }
export interface TriageResult {
  suggestion_id: number;
  suggestion: TriageSuggestion;
  provider: string;
  mode: "live" | "mock" | "fallback";
  model: string | null;
  input_tokens: number | null;
  output_tokens: number | null;
  latency_ms: number;
  fallback_used: boolean;
  fallback_reason: string | null;
  structured_output_valid: boolean | null;
  prompt_version: string;
}

export interface ProblemDetails {
  title?: string;
  detail?: string;
  status?: number;
}
