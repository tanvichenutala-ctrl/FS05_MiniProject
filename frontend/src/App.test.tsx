import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "./App";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

const ticket = { id: 7, title: "Laptop repair", description: "Screen flickers", status: "open", category: "hardware", priority: "high", owner_id: 1, created_at: "2026-11-25T10:00:00Z", sla_due_at: "2026-11-26T10:00:00Z", is_overdue: false };
const user = { id: 1, name: "Demo Employee", email: "employee@example.test", role: "employee" };
const summary = { open: 1, in_progress: 0, closed: 0, overdue: 0 };
function jsonResponse(data: unknown, status = 200) { return new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } }); }
function responseFor(url: string) {
  if (url.endsWith("/auth/token")) return jsonResponse({ access_token: "test-token", token_type: "bearer" });
  if (url.endsWith("/auth/me")) return jsonResponse(user);
  if (url.endsWith("/tickets/summary")) return jsonResponse(summary);
  if (url.endsWith("/agent/actions/pending")) return jsonResponse([]);
  if (url.includes("/tickets?")) return jsonResponse({ items: [ticket], total: 1, limit: 50, offset: 0 });
  if (url.endsWith("/tickets/7/comments")) return jsonResponse([]);
  if (url.endsWith("/ai/similar-tickets/7")) return jsonResponse({ ticket_id: 7, embedding_provider: "mock", latency_ms: 3, items: [{ id: "KB-001", title: "Laptop display flickers", resolution: "Updated the display driver.", score: 0.912 }] });
  if (url.endsWith("/tickets/7")) return jsonResponse(ticket);
  return jsonResponse({});
}

async function signIn() {
  const actor = userEvent.setup();
  await actor.type(screen.getByLabelText("Email"), user.email);
  await actor.type(screen.getByLabelText("Password"), "training-password");
  await actor.click(screen.getByRole("button", { name: "Sign in" }));
  return actor;
}

describe("FS05 SLA ticket frontend", () => {
  it("requires login then shows the queue and summary", async () => {
    vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL) => responseFor(String(input))));
    render(<App />);
    expect(screen.getByRole("heading", { name: "Sign in to Service Desk" })).toBeInTheDocument();
    await signIn();
    expect(await screen.findByRole("button", { name: "Open ticket Laptop repair" })).toBeInTheDocument();
    expect(screen.getByText("1", { selector: ".summary-card strong" })).toBeInTheDocument();
    expect(screen.getByText(/Due/)).toBeInTheDocument();
  });

  it("shows loading while the authenticated queue request is pending", async () => {
    let finish!: (response: Response) => void;
    const fetchMock = vi.fn((input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/tickets/summary")) return new Promise<Response>((resolve) => { finish = resolve; });
      return Promise.resolve(responseFor(url));
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);
    await signIn();
    expect(await screen.findByRole("status")).toHaveTextContent("Loading tickets");
    finish(jsonResponse(summary));
    expect(await screen.findByRole("button", { name: "Open ticket Laptop repair" })).toBeInTheDocument();
  });

  it("shows a retryable error if the ticket API is down after login", async () => {
    let signedIn = false;
    const fetchMock = vi.fn((input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/auth/token")) return Promise.resolve(jsonResponse({ access_token: "test-token" }));
      if (url.endsWith("/auth/me")) { signedIn = true; return Promise.resolve(jsonResponse(user)); }
      if (signedIn) return Promise.reject(new TypeError("Failed to fetch"));
      return Promise.resolve(jsonResponse({}));
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);
    await signIn();
    expect(await screen.findByRole("alert")).toHaveTextContent("Couldn’t reach the ticket API");
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });

  it("validates create form and does not send invalid data", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => responseFor(String(input)));
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);
    const actor = await signIn();
    await waitFor(() => expect(screen.getByRole("button", { name: "Create ticket" })).toBeEnabled());
    const beforeSubmit = fetchMock.mock.calls.length;
    await actor.click(screen.getByRole("button", { name: "Create ticket" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Enter a title and description");
    expect(fetchMock).toHaveBeenCalledTimes(beforeSubmit);
  });

  it("opens details and adds a comment with the bearer token", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/tickets/7/comments") && init?.method === "POST") return jsonResponse({ id: 2, ticket_id: 7, body: "Please check the display cable.", created_at: "2026-11-25T10:00:00Z" }, 201);
      return responseFor(url);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);
    const actor = await signIn();
    await actor.click(await screen.findByRole("button", { name: "Open ticket Laptop repair" }));
    expect(await screen.findByText(/SLA due/)).toBeInTheDocument();
    expect(await screen.findByText("Similar resolved tickets")).toBeInTheDocument();
    expect(await screen.findByText("Score 0.912")).toBeInTheDocument();
    await actor.type(screen.getByLabelText("Add a comment"), "Please check the display cable.");
    await actor.click(screen.getByRole("button", { name: "Add comment" }));
    expect(await screen.findByText("Please check the display cable.")).toBeInTheDocument();
    await waitFor(() => expect(fetchMock.mock.calls.some(([, init]) => new Headers(init?.headers).get("Authorization") === "Bearer test-token")).toBe(true));
  });

  it("shows the triage suggestion, lets the user override it, then records the decision", async () => {
    const createdTicket = { ...ticket, id: 8, title: "VPN unavailable", category: "network", priority: "high" };
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/ai/triage")) return jsonResponse({ suggestion_id: 42, suggestion: { category: "network", priority: "high", suggested_reply: "We will review the connection issue." }, provider: "mock", mode: "mock", model: null, input_tokens: null, output_tokens: null, latency_ms: 1, fallback_used: false, fallback_reason: null, structured_output_valid: null, prompt_version: "triage-v1" });
      if (url.endsWith("/tickets") && init?.method === "POST") return jsonResponse(createdTicket, 201);
      if (url.endsWith("/ai/triage/42/decision")) return jsonResponse({ suggestion_id: 42, decision: "overridden", logged: true });
      return responseFor(url);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);
    const actor = await signIn();
    await actor.type(screen.getByLabelText(/Title/), "VPN unavailable");
    await actor.type(screen.getByLabelText(/Description/), "The VPN cannot connect.");
    await actor.click(screen.getByRole("button", { name: "Suggest category, priority & reply" }));
    expect(await screen.findByText("Demo mode: no external API was called. Review and edit all fields.")).toBeInTheDocument();
    await actor.selectOptions(screen.getByLabelText("Category"), "software");
    await actor.click(screen.getByRole("button", { name: "Create ticket" }));
    await waitFor(() => expect(fetchMock.mock.calls.some(([url, init]) => String(url).endsWith("/ai/triage/42/decision") && init?.method === "POST")).toBe(true));
    const createCall = fetchMock.mock.calls.find(([url, init]) => String(url).endsWith("/tickets") && init?.method === "POST");
    expect(JSON.parse(String(createCall?.[1]?.body))).toMatchObject({ category: "software", priority: "high" });
    const decisionCall = fetchMock.mock.calls.find(([url]) => String(url).endsWith("/ai/triage/42/decision"));
    expect(JSON.parse(String(decisionCall?.[1]?.body))).toMatchObject({ ticket_id: 8, category: "software", priority: "high" });
  });

  it("renders text from the authenticated streaming assistant endpoint", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/ai/chat/stream")) {
        return new Response('data: {"delta":"Streamed answer"}\n\ndata: [DONE]\n\n', { status: 200, headers: { "Content-Type": "text/event-stream" } });
      }
      return responseFor(url);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);
    const actor = await signIn();
    await actor.type(screen.getByLabelText("Ask a question"), "How should I triage a ticket?");
    await actor.click(screen.getByRole("button", { name: "Ask assistant" }));
    expect(await screen.findByText("Streamed answer")).toBeInTheDocument();
  });

  it("uses ticket tools and requires a separate human approval to post a comment", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/agent/ask")) return jsonResponse({
        answer: "Ticket #7 — Laptop repair: status in_progress, priority high, category hardware.",
        mode: "mock", steps: 2, max_steps: 4,
        tool_calls: [{ id: 1, tool_name: "search_tickets", arguments: { query: "laptop" }, result_summary: "Found 1 visible ticket(s).", outcome: "success", approval_required: false, created_at: "2026-11-30T10:00:00Z" }],
      });
      if (url.endsWith("/agent/actions") && init?.method === "POST") return jsonResponse({ id: 17, ticket_id: 7, body: "We will inspect the laptop tomorrow.", status: "pending", created_at: "2026-11-30T10:00:00Z", decided_at: null }, 201);
      if (url.endsWith("/agent/actions/17/approve")) return jsonResponse({ action_id: 17, status: "approved", comment_id: 21 });
      return responseFor(url);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);
    const actor = await signIn();
    await actor.type(screen.getByLabelText("Ask about your tickets"), "What is the status of my laptop ticket?");
    await actor.click(screen.getByRole("button", { name: "Ask ticket assistant" }));
    expect(await screen.findByText(/Ticket #7 — Laptop repair/)).toBeInTheDocument();
    expect(await screen.findByText(/Mode: mock/)).toBeInTheDocument();

    await actor.type(screen.getByLabelText("Ticket number"), "7");
    await actor.type(screen.getByLabelText("Comment to review"), "We will inspect the laptop tomorrow.");
    await actor.click(screen.getByRole("button", { name: "Create pending proposal" }));
    expect(await screen.findByText(/has not been posted/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Approve and post" })).toBeInTheDocument();
    expect(fetchMock.mock.calls.some(([url]) => String(url).endsWith("/tickets/7/comments"))).toBe(false);

    await actor.click(screen.getByRole("button", { name: "Approve and post" }));
    expect(await screen.findByText("Approved. The comment was posted.")).toBeInTheDocument();
    expect(fetchMock.mock.calls.some(([url]) => String(url).endsWith("/agent/actions/17/approve"))).toBe(true);
  });
});

