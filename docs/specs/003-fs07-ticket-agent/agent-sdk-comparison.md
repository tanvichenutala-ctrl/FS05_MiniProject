# Agent SDK comparison note

The FS07 implementation uses a deterministic mock agent because no provider API key is configured. It demonstrates the bounded tool loop, application-side ticket authorization, approval workflow, and trace logging without making a model request.

If the same two-tool flow were implemented with the Claude Agent SDK, the provider-specific agent construction, model invocation, and tool-loop management would change. The `search_tickets` and `get_ticket` tool contracts could remain the same. `add_comment` must remain a pending proposal; approval must still be checked by the application/tool layer after a separate human action, not trusted from model instructions or tool arguments.

This is a design comparison only; no Claude Agent SDK call is made in mock mode.
