# FS07 tool permission table

| Tool | Permission | Direct side effect | Approval |
|---|---|---|---|
| `search_tickets` | Read tickets visible to the authenticated caller | None | No |
| `get_ticket` | Read one ticket visible to the authenticated caller | None | No |
| `add_comment` | Propose a comment on a visible ticket | Creates a pending proposal only | Yes; separate authenticated approval endpoint creates the comment |

The MCP server does not expose an approval tool. A model cannot approve its own write. Employees are scoped to their own tickets and agents can access all tickets, matching the existing API authorization rules.
