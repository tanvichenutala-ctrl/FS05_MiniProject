import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "./App";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

const ticket = { id: 7, title: "Laptop repair", description: "Screen flickers", status: "open", priority: "high", owner_id: 1, created_at: "2026-11-25T10:00:00Z", sla_due_at: "2026-11-26T10:00:00Z", is_overdue: false };
const user = { id: 1, name: "Demo Employee", email: "employee@example.test", role: "employee" };
const summary = { open: 1, in_progress: 0, closed: 0, overdue: 0 };
function jsonResponse(data: unknown, status = 200) { return new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } }); }
function responseFor(url: string) {
  if (url.endsWith("/auth/token")) return jsonResponse({ access_token: "test-token", token_type: "bearer" });
  if (url.endsWith("/auth/me")) return jsonResponse(user);
  if (url.endsWith("/tickets/summary")) return jsonResponse(summary);
  if (url.includes("/tickets?")) return jsonResponse({ items: [ticket], total: 1, limit: 50, offset: 0 });
  if (url.endsWith("/tickets/7/comments")) return jsonResponse([]);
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
    await actor.type(screen.getByLabelText("Add a comment"), "Please check the display cable.");
    await actor.click(screen.getByRole("button", { name: "Add comment" }));
    expect(await screen.findByText("Please check the display cable.")).toBeInTheDocument();
    await waitFor(() => expect(fetchMock.mock.calls.some(([, init]) => new Headers(init?.headers).get("Authorization") === "Bearer test-token")).toBe(true));
  });
});
