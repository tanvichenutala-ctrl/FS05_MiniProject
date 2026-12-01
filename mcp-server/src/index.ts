import { McpServer } from "@modelcontextprotocol/server";
import { serveStdio } from "@modelcontextprotocol/server/stdio";
import * as z from "zod/v4";

const API_BASE = (process.env.TICKET_API_BASE_URL ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const API_TOKEN = process.env.TICKET_API_TOKEN ?? "";

type JsonRecord = Record<string, unknown>;

async function callApi(path: string, init: RequestInit = {}): Promise<{ ok: boolean; status: number; data: unknown }> {
  if (!API_TOKEN) {
    return { ok: false, status: 401, data: { detail: "Set a short-lived TICKET_API_TOKEN in the MCP process environment." } };
  }
  try {
    const response = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        Authorization: `Bearer ${API_TOKEN}`,
        ...(init.body ? { "Content-Type": "application/json" } : {}),
        ...init.headers,
      },
    });
    const data = await response.json().catch(() => ({ detail: `API returned HTTP ${response.status}.` }));
    return { ok: response.ok, status: response.status, data };
  } catch {
    return { ok: false, status: 503, data: { detail: "Ticket API is unavailable. Start the local FastAPI server and retry." } };
  }
}

function resultText(data: unknown, isError = false) {
  return { content: [{ type: "text" as const, text: JSON.stringify(data, null, 2) }], ...(isError ? { isError: true } : {}) };
}

function createServer() {
  const server = new McpServer({ name: "seanergy-ticket-assistant", version: "1.0.0" });

  server.registerTool(
    "search_tickets",
    {
      description: "Search tickets visible to the authenticated employee or agent. Read-only; ticket access is enforced by the FastAPI API.",
      inputSchema: z.object({ query: z.string().trim().min(1).max(100).describe("Distinct fictional ticket words or a short phrase") }),
    },
    async ({ query }) => {
      const response = await callApi(`/agent/tools/search_tickets?query=${encodeURIComponent(query)}`);
      return resultText(response.data, !response.ok);
    },
  );

  server.registerTool(
    "get_ticket",
    {
      description: "Read one ticket and its recent comments if the authenticated caller is allowed to see it. Read-only.",
      inputSchema: z.object({ ticket_id: z.number().int().positive() }),
    },
    async ({ ticket_id }) => {
      const response = await callApi(`/agent/tools/tickets/${ticket_id}`);
      return resultText(response.data, !response.ok);
    },
  );

  server.registerTool(
    "add_comment",
    {
      description: "Propose a comment for a ticket. This tool NEVER posts a comment. It creates a pending action that a human must approve in the authenticated service desk UI.",
      inputSchema: z.object({ ticket_id: z.number().int().positive(), body: z.string().trim().min(1).max(800) }),
    },
    async ({ ticket_id, body }) => {
      const response = await callApi("/agent/actions", {
        method: "POST",
        body: JSON.stringify({ ticket_id, body }),
      });
      const data = response.data as JsonRecord;
      if (!response.ok) return resultText(data, true);
      return resultText({
        ...data,
        notice: "Pending approval. No comment has been posted. A human must approve this action in the service desk UI.",
      });
    },
  );

  return server;
}

void serveStdio(createServer);
console.error("Seanergy ticket MCP server started on stdio.");
