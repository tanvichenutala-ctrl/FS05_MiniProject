import type { AgentPendingAction, AgentTurn, ProblemDetails, Ticket, TicketCategory, TicketComment, TicketPage, TicketPriority, TicketStatus, TicketSummary, SimilarTicketsResult, TriageResult, User } from "../types";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
const DEMO_LOADING_DELAY_MS = Number(import.meta.env.VITE_DEMO_LOADING_DELAY_MS || 0);

async function request<T>(path: string, token?: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  if (init?.body && !(init.body instanceof URLSearchParams)) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!response.ok) {
    let problem: ProblemDetails = {};
    try { problem = (await response.json()) as ProblemDetails; } catch { /* Use status fallback. */ }
    throw new Error(problem.detail || problem.title || `Request failed (${response.status})`);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export async function login(email: string, password: string): Promise<string> {
  const form = new URLSearchParams({ username: email, password });
  const result = await request<{ access_token: string }>("/auth/token", undefined, { method: "POST", body: form });
  return result.access_token;
}

export function getCurrentUser(token: string): Promise<User> { return request<User>("/auth/me", token); }

export async function listTickets(token: string, filters: { status?: TicketStatus | ""; priority?: TicketPriority | "" }): Promise<TicketPage> {
  const params = new URLSearchParams({ limit: "50", offset: "0" });
  if (filters.status) params.set("status", filters.status);
  if (filters.priority) params.set("priority", filters.priority);
  if (import.meta.env.DEV && DEMO_LOADING_DELAY_MS > 0) await new Promise((resolve) => window.setTimeout(resolve, DEMO_LOADING_DELAY_MS));
  return request<TicketPage>(`/tickets?${params.toString()}`, token);
}

export function getTicket(token: string, id: number): Promise<Ticket> { return request<Ticket>(`/tickets/${id}`, token); }
export function listComments(token: string, id: number): Promise<TicketComment[]> { return request<TicketComment[]>(`/tickets/${id}/comments`, token); }
export function getTicketSummary(token: string): Promise<TicketSummary> { return request<TicketSummary>("/tickets/summary", token); }
export function getSimilarTickets(token: string, id: number): Promise<SimilarTicketsResult> { return request<SimilarTicketsResult>(`/ai/similar-tickets/${id}`, token, { method: "POST" }); }
export function createTicket(token: string, input: { title: string; description: string; priority: TicketPriority; category?: TicketCategory; owner_id: number }): Promise<Ticket> {
  return request<Ticket>("/tickets", token, { method: "POST", body: JSON.stringify({ ...input, category: input.category ?? "other", status: "open" }) });
}

export function requestTriage(token: string, input: { title: string; description: string }): Promise<TriageResult> {
  return request<TriageResult>("/ai/triage", token, { method: "POST", body: JSON.stringify(input) });
}

export function recordTriageDecision(token: string, suggestionId: number, decision: { ticket_id: number; category: TicketCategory; priority: TicketPriority; suggested_reply: string }): Promise<{ suggestion_id: number; decision: "accepted" | "overridden"; logged: boolean }> {
  return request(`/ai/triage/${suggestionId}/decision`, token, { method: "POST", body: JSON.stringify(decision) });
}

export function askTicketAgent(token: string, message: string): Promise<AgentTurn> {
  return request<AgentTurn>("/agent/ask", token, { method: "POST", body: JSON.stringify({ message }) });
}

export function proposeAgentComment(token: string, ticketId: number, body: string): Promise<AgentPendingAction> {
  return request<AgentPendingAction>("/agent/actions", token, { method: "POST", body: JSON.stringify({ ticket_id: ticketId, body }) });
}

export function listPendingAgentActions(token: string): Promise<AgentPendingAction[]> {
  return request<AgentPendingAction[]>("/agent/actions/pending", token);
}

export function decideAgentAction(token: string, actionId: number, decision: "approve" | "reject"): Promise<{ action_id: number; status: "approved" | "rejected"; comment_id?: number | null }> {
  return request(`/agent/actions/${actionId}/${decision}`, token, { method: "POST" });
}

export async function streamAssistantReply(token: string, message: string, onDelta: (text: string) => void): Promise<void> {
  const response = await fetch(`${API_BASE}/ai/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({ message }),
  });
  if (!response.ok || !response.body) {
    let problem: ProblemDetails = {};
    try { problem = await response.json() as ProblemDetails; } catch { /* Use status fallback. */ }
    throw new Error(problem.detail || problem.title || `Request failed (${response.status})`);
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let pending = "";
  while (true) {
    const { value, done } = await reader.read();
    pending += decoder.decode(value, { stream: !done });
    const events = pending.split("\n\n");
    pending = events.pop() ?? "";
    for (const event of events) {
      const data = event.split("\n").find((line) => line.startsWith("data: "))?.slice(6);
      if (!data || data === "[DONE]") continue;
      const parsed = JSON.parse(data) as { delta?: string };
      if (parsed.delta) onDelta(parsed.delta);
    }
    if (done) break;
  }
}
export function updateTicketStatus(token: string, id: number, status: TicketStatus): Promise<Ticket> {
  return request<Ticket>(`/tickets/${id}`, token, { method: "PATCH", body: JSON.stringify({ status }) });
}
export function updateTicketPriority(token: string, id: number, priority: TicketPriority): Promise<Ticket> {
  return request<Ticket>(`/tickets/${id}`, token, { method: "PATCH", body: JSON.stringify({ priority }) });
}
export function createComment(token: string, id: number, body: string): Promise<TicketComment> {
  return request<TicketComment>(`/tickets/${id}/comments`, token, { method: "POST", body: JSON.stringify({ body }) });
}


