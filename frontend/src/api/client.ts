import type { ProblemDetails, Ticket, TicketComment, TicketPage, TicketPriority, TicketStatus } from "../types";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

const DEMO_LOADING_DELAY_MS = Number(import.meta.env.VITE_DEMO_LOADING_DELAY_MS || 0);

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    let problem: ProblemDetails = {};
    try {
      problem = (await response.json()) as ProblemDetails;
    } catch {
      // Keep a useful fallback if the API returns an empty or non-JSON error.
    }
    throw new Error(problem.detail || problem.title || `Request failed (${response.status})`);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export async function listTickets(
  filters: { status?: TicketStatus | ""; priority?: TicketPriority | "" },
): Promise<TicketPage> {
  const params = new URLSearchParams({ limit: "50", offset: "0" });
  if (filters.status) params.set("status", filters.status);
  if (filters.priority) params.set("priority", filters.priority);

  if (import.meta.env.DEV && DEMO_LOADING_DELAY_MS > 0) {
    await new Promise((resolve) =>
      window.setTimeout(resolve, DEMO_LOADING_DELAY_MS),
    );
  }

  return request<TicketPage>(`/tickets?${params.toString()}`);
}

export function getTicket(id: number): Promise<Ticket> {
  return request<Ticket>(`/tickets/${id}`);
}

export function listComments(id: number): Promise<TicketComment[]> {
  return request<TicketComment[]>(`/tickets/${id}/comments`);
}

export function createTicket(input: { title: string; description: string; priority: TicketPriority; owner_id: number }): Promise<Ticket> {
  return request<Ticket>("/tickets", { method: "POST", body: JSON.stringify({ ...input, status: "open" }) });
}

export function updateTicketStatus(id: number, status: TicketStatus): Promise<Ticket> {
  return request<Ticket>(`/tickets/${id}`, { method: "PATCH", body: JSON.stringify({ status }) });
}

export function createComment(id: number, body: string): Promise<TicketComment> {
  return request<TicketComment>(`/tickets/${id}/comments`, { method: "POST", body: JSON.stringify({ body }) });
}
