import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "./App";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

const ticket = { id: 7, title: "Laptop repair", description: "Screen flickers", status: "open", priority: "high", owner_id: 1, created_at: "2026-11-25T10:00:00" };
function jsonResponse(data: unknown, status = 200) {
  return new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });
}

describe("ticket frontend states", () => {
  it("shows loading, then a keyed ticket card", async () => {
    let finish!: (response: Response) => void;
    vi.stubGlobal("fetch", vi.fn(() => new Promise<Response>((resolve) => { finish = resolve; })));
    render(<App />);
    expect(screen.getByRole("status")).toHaveTextContent("Loading tickets");
    finish(jsonResponse({ items: [ticket], total: 1, limit: 50, offset: 0 }));
    expect(await screen.findByRole("button", { name: "Open ticket Laptop repair" })).toBeInTheDocument();
  });

  it("shows a useful empty state", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse({ items: [], total: 0, limit: 50, offset: 0 })));
    render(<App />);
    expect(await screen.findByText("No matching tickets")).toBeInTheDocument();
  });

  it("shows an API error and retry control when the backend is down", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent("Couldn’t reach the ticket API");
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });

  it("validates the create form before sending", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ items: [], total: 0, limit: 50, offset: 0 }));
    vi.stubGlobal("fetch", fetchMock);
    const user = userEvent.setup();
    render(<App />);
    await waitFor(() => expect(screen.queryByText("Loading tickets…")).not.toBeInTheDocument());
    await user.click(screen.getByRole("button", { name: "Create ticket" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Enter a title and description");
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });
});
